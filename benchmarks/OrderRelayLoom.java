import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.FutureTask;
import org.springframework.core.task.VirtualThreadTaskExecutor;

/** Replays OrderRelay visits on Spring's Java Loom task executor. */
public class OrderRelayLoom {
    record Step(int station, int waitUs, int iterations) {}
    record Result(int order, int checksum, Long ackNs, long completionNs, long worker) {}

    static LinkedHashMap<Integer, List<Step>> readTrace(Path path) throws Exception {
        var orders = new LinkedHashMap<Integer, List<Step>>();
        try (var reader = Files.newBufferedReader(path, StandardCharsets.US_ASCII)) {
            if (!"order_id,station,wait_us,iterations".equals(reader.readLine())) {
                throw new IllegalArgumentException("unexpected trace header");
            }
            int previousId = 0;
            for (String line; (line = reader.readLine()) != null;) {
                String[] fields = line.split(",", -1);
                if (fields.length != 4) throw new IllegalArgumentException("invalid trace row");
                int id = Integer.parseInt(fields[0]);
                int station = Integer.parseInt(fields[1]);
                int waitUs = Integer.parseInt(fields[2]);
                int iterations = Integer.parseInt(fields[3]);
                if (id <= 0 || id < previousId || station < 1 || station > 6
                    || waitUs < 0 || iterations < 0 || iterations > 10_000_000) {
                    throw new IllegalArgumentException("invalid trace row: " + line);
                }
                orders.computeIfAbsent(id, ignored -> new ArrayList<>())
                      .add(new Step(station, waitUs, iterations));
                previousId = id;
            }
        }
        if (orders.isEmpty()) throw new IllegalArgumentException("trace is empty");
        return orders;
    }

    static Result runOrder(int id, List<Step> steps, long released) throws InterruptedException {
        Thread thread = Thread.currentThread();
        if (!thread.isVirtual()) throw new IllegalStateException("Loom task must be virtual");
        int state = id;
        Long ack = null;
        for (var step : steps) {
            if (step.waitUs() > 0) {
                Thread.sleep(step.waitUs() / 1000, (step.waitUs() % 1000) * 1000);
            }
            state ^= step.station();
            for (int i = 0; i < step.iterations(); i++) {
                state = 1_664_525 * state + 1_013_904_223; // int overflow gives modulo 2^32
            }
            if (step.station() == 3) ack = System.nanoTime() - released;
        }
        return new Result(id, state, ack, System.nanoTime() - released, thread.threadId());
    }

    static String p95Ms(List<Long> values) {
        if (values.isEmpty()) return "null";
        var sorted = values.stream().sorted().toList();
        int rank = (int) Math.ceil(0.95 * sorted.size());
        return Double.toString(sorted.get(rank - 1) / 1e6);
    }

    static String sample(List<Result> results, long elapsed) throws Exception {
        var digest = MessageDigest.getInstance("SHA-256");
        var acks = new ArrayList<Long>();
        var completion = new ArrayList<Long>();
        var workers = new java.util.HashSet<Long>();
        for (var result : results) {
            String row = result.order() + ":" + Integer.toUnsignedString(result.checksum()) + "\n";
            digest.update(row.getBytes(StandardCharsets.US_ASCII));
            if (result.ackNs() != null) acks.add(result.ackNs());
            completion.add(result.completionNs());
            workers.add(result.worker());
        }
        return String.format(Locale.ROOT,
            "{\"orders\":%d,\"acks\":%d,\"checksum\":\"%s\",\"wall_ms\":%.9f," +
            "\"orders_per_second\":%.9f,\"ack_p95_ms\":%s,\"completion_p95_ms\":%s," +
            "\"worker_ids_observed\":%d}",
            results.size(), acks.size(), HexFormat.of().formatHex(digest.digest()),
            elapsed / 1e6, results.size() * 1e9 / elapsed, p95Ms(acks),
            p95Ms(completion), workers.size());
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 4) throw new IllegalArgumentException(
            "usage: OrderRelayLoom <trace> <batch> <warmups> <repeats>");
        var orders = new ArrayList<>(readTrace(Path.of(args[0])).entrySet());
        int size = Integer.parseInt(args[1]);
        int warmups = Integer.parseInt(args[2]);
        int repeats = Integer.parseInt(args[3]);
        if (size < 1 || warmups < 0 || repeats < 1) {
            throw new IllegalArgumentException("invalid batch, warmups or repeats");
        }
        var executor = new VirtualThreadTaskExecutor("orderrelay-");
        var samples = new ArrayList<String>();
        for (int run = 0; run < warmups + repeats; run++) {
            var results = new ArrayList<Result>();
            long start = System.nanoTime();
            for (int i = 0; i < orders.size(); i += size) {
                var pending = new ArrayList<FutureTask<Result>>();
                long released = System.nanoTime();
                for (var order : orders.subList(i, Math.min(i + size, orders.size()))) {
                    var task = new FutureTask<>(() -> runOrder(order.getKey(), order.getValue(), released));
                    pending.add(task);
                    executor.execute(task);
                }
                for (var task : pending) results.add(task.get());
            }
            long elapsed = System.nanoTime() - start;
            if (run >= warmups) samples.add(sample(results, elapsed));
        }
        System.out.printf(Locale.ROOT,
            "{\"mechanism\":\"spring-loom\",\"version\":\"%s\",\"batch\":%d,\"warmups\":%d," +
            "\"samples\":[%s]}%n", Runtime.version(), size, warmups, String.join(",", samples));
    }
}
