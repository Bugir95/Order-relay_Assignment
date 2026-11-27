package orderrelay.benchmark;

import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.lang.management.ManagementFactory;
import com.sun.management.OperatingSystemMXBean;

/** Java 21 Project Loom runner over the common CSV workload trace. */
public class VirtualThreadBenchmark {
    static class Request {
        int id; double arrival; double[] service=new double[6];
    }
    static class Station {
        final Semaphore servers;
        final int capacity;
        int inSystem=0;
        Station(int count,int cap){servers=count==0?null:new Semaphore(count,true);capacity=cap;}
        synchronized boolean admit(){
            if(capacity>0 && inSystem>=capacity)return false;
            inSystem++; return true;
        }
        synchronized void leave(){inSystem--;}
    }
    static double percentile(List<Double> xs,double q){
        if(xs.isEmpty())return 0;
        double[] a=xs.stream().mapToDouble(Double::doubleValue).sorted().toArray();
        return a[Math.min(a.length-1,Math.max(0,(int)Math.ceil(a.length*q)-1))];
    }
    static void sleepScaled(double seconds,double scale) throws InterruptedException {
        long nanos=(long)(seconds*scale*1_000_000_000L);
        if(nanos>0) TimeUnit.NANOSECONDS.sleep(nanos);
    }
    public static void main(String[] args) throws Exception {
        if(args.length<2){System.err.println("Usage: java ... VirtualThreadBenchmark trace.csv time_scale");System.exit(2);}
        Path trace=Path.of(args[0]); double scale=Double.parseDouble(args[1]);
        if (!Double.isFinite(scale) || scale <= 0) throw new IllegalArgumentException("scale must be finite and positive");
        int availableProcessors=Runtime.getRuntime().availableProcessors();
        Path stationConfig=Path.of(trace.toString()+".stations.csv");
        List<Station> stationList=new ArrayList<>();
        int maxPaymentRetries=3; double retryBackoff=0.1;
        try(BufferedReader configReader=Files.newBufferedReader(stationConfig)){
            configReader.readLine();
            String cfg;
            while((cfg=configReader.readLine())!=null){
                String[] c=cfg.split(",",-1);
                int servers=c[2].isEmpty()?0:Integer.parseInt(c[2]);
                int capacity=c[3].isEmpty()?-1:Integer.parseInt(c[3]);
                maxPaymentRetries=Integer.parseInt(c[4]);
                retryBackoff=Double.parseDouble(c[5]);
                stationList.add(new Station(servers,capacity));
            }
        }
        if(stationList.size()!=6)throw new IllegalArgumentException("Expected six station rows in shared sidecar");
        final int paymentRetryLimit=maxPaymentRetries;
        final double retryBackoffSeconds=retryBackoff;
        List<Request> rows=new ArrayList<>();
        try(BufferedReader br=Files.newBufferedReader(trace)){
            String line=br.readLine();
            while((line=br.readLine())!=null){
                String[] p=line.split(",");
                Request r=new Request(); r.id=Integer.parseInt(p[0]);r.arrival=Double.parseDouble(p[1]);
                for(int i=0;i<6;i++)r.service[i]=Double.parseDouble(p[i+2]);
                rows.add(r);
            }
        }
        Station[] stations=stationList.toArray(new Station[0]);
        List<Double> latencies=Collections.synchronizedList(new ArrayList<>());
        AtomicInteger completed=new AtomicInteger(),dropped=new AtomicInteger();
        OperatingSystemMXBean os=(OperatingSystemMXBean)ManagementFactory.getOperatingSystemMXBean();
        long cpu0=os.getProcessCpuTime(), start=System.nanoTime();
        ExecutorService executor=Executors.newVirtualThreadPerTaskExecutor();
        List<Future<?>> futures=new ArrayList<>();
        for(Request r:rows) futures.add(executor.submit(()->{
            try{
                long arrivalDeadline=start+(long)(r.arrival*scale*1_000_000_000L);
                long arrivalDelay=arrivalDeadline-System.nanoTime();
                if(arrivalDelay>0)TimeUnit.NANOSECONDS.sleep(arrivalDelay);
                long requestStart=arrivalDeadline;
                int i=0,paymentRetries=0; boolean cancelled=false;
                while(i<6){
                    Station s=stations[i];
                    if(!s.admit()){
                        if(i==3 && paymentRetries<paymentRetryLimit){
                            paymentRetries++; sleepScaled(retryBackoffSeconds,scale); continue;
                        }
                        if(i==3 || i==4){cancelled=true;i=5;continue;}
                        dropped.incrementAndGet();
                        latencies.add((System.nanoTime()-requestStart)/1e9);return;
                    }
                    try{
                        if(s.servers!=null)s.servers.acquire();
                        try{sleepScaled(r.service[i],scale);}finally{if(s.servers!=null)s.servers.release();}
                    }finally{s.leave();}
                    i++;
                }
                if(cancelled)dropped.incrementAndGet(); else completed.incrementAndGet();
                latencies.add((System.nanoTime()-requestStart)/1e9);
            }catch(InterruptedException e){Thread.currentThread().interrupt();dropped.incrementAndGet();}
        }));
        for(Future<?> f:futures)f.get();
        executor.close();
        double wall=(System.nanoTime()-start)/1e9;
        double cpu=(os.getProcessCpuTime()-cpu0)/1e9;
        double mean=latencies.stream().mapToDouble(Double::doubleValue).average().orElse(0);
        double median=percentile(latencies,.5),p95=percentile(latencies,.95);
        long heap=Runtime.getRuntime().totalMemory()-Runtime.getRuntime().freeMemory();
        System.out.printf(Locale.ROOT,
          "{\"mechanism\":\"java21_virtual_threads\",\"requests_submitted\":%d,\"requests_completed\":%d,\"requests_dropped\":%d,\"throughput_rps\":%.9f,\"mean_response_time_s\":%.9f,\"median_response_time_s\":%.9f,\"p95_response_time_s\":%.9f,\"cpu_time_s\":%.9f,\"cpu_utilization_one_core_pct\":%.6f,\"heap_used_bytes_end\":%d,\"wall_time_s\":%.9f,\"time_scale\":%.9f,\"available_processors\":%d,\"virtual_thread_per_request\":true}%n",
          rows.size(),completed.get(),dropped.get(),wall==0?0:completed.get()/wall,mean,median,p95,cpu,wall==0?0:100*cpu/wall,heap,wall,scale,availableProcessors);
    }
}
