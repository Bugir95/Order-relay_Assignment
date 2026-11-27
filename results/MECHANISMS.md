# Số liệu so sánh ba cơ chế

Mỗi profile gồm 159 đơn có ít nhất một lượt phục vụ hoàn tất, với 159 ACK
và 808 lượt phục vụ. Các đường dẫn `mechanisms_*_measurements.json` chứa
từng lần đo, checksum đầu ra và thông tin runtime. File CSV là workload
chung; file `.model.json` chứa cấu hình và chỉ số thời gian ảo.

| Profile | Trace | Bản ghi đo |
| --- | --- | --- |
| Chờ timer | [CSV](mechanisms_timer.csv) | [JSON](mechanisms_timer_measurements.json) |
| CPU | [CSV](mechanisms_cpu.csv) | [JSON](mechanisms_cpu_measurements.json) |

## Kết quả đo

Các ô là trung vị của 5 mẫu sau warm-up. p95 được tính trong từng mẫu
rồi lấy trung vị của 5 giá trị p95. Thời gian tính bằng ms.

| Profile | Cơ chế | Toàn lượt (ms) | Đơn/giây | p95 ACK (ms) | p95 hoàn tất replay (ms) |
| --- | --- | ---: | ---: | ---: | ---: |
| Chờ timer | asyncio | 1.668,06 | 95,32 | 62,12 | 156,00 |
| Chờ timer | Python kernel thread | 1.676,95 | 94,81 | 143,58 | 181,28 |
| Chờ timer | Spring Loom | 1.675,12 | 94,92 | 61,83 | 155,87 |
| CPU | asyncio | 2.280,71 | 69,72 | 226,71 | 233,32 |
| CPU | Python kernel thread | 5.455,51 | 29,14 | 552,33 | 585,25 |
| CPU | Spring Loom | 2,67 | 59.586,27 | 0,29 | 0,30 |

- **Tải chờ timer.** Ba cách chạy đạt khoảng 95 đơn/giây. Pool 4 kernel
  thread có p95 ACK cao hơn. Mỗi batch phát tối đa 16 đơn nên đơn chờ
  worker cũng góp vào thời gian ACK. Cần đo thêm các cỡ pool để tách
  ảnh hưởng của cỡ pool khỏi ảnh hưởng của cơ chế.
- **Tải CPU.** Vòng lặp số nguyên JVM hoàn tất nhanh hơn CPython trong
  phép thử này. Java và Python có chi phí runtime khác nhau, và JVM có
  JIT. Kết quả gộp chi phí thực thi vòng lặp với chi phí điều
  phối. Số liệu này không định lượng lợi ích riêng của virtual thread.
  So sánh hai mode Python cũng thay đổi cả điều phối và trạng thái GIL.

## Tái chạy

Cần CPython 3.13+ free-threaded, JDK 21+ và Spring Framework
`spring-core-6.2.15.jar`. Môi trường đo dùng CPython 3.13.11t và
Microsoft OpenJDK 21.0.13.1. Chạy các lệnh sau từ thư mục gốc của repo.
Dùng đường dẫn tới executable và JAR của máy chạy.

```text
python -m orderrelay.benchmark.trace results/mechanisms_timer.csv --wait-scale 0.01 --iterations 100
python -m orderrelay.benchmark.trace results/mechanisms_cpu.csv --wait-scale 0 --iterations 30000
python -m orderrelay.benchmark.compare results/mechanisms_timer.csv --python-free <python3.13t> --java <java> --javac <javac> --spring-core <spring-core.jar> --output results/mechanisms_timer_measurements.json
python -m orderrelay.benchmark.compare results/mechanisms_cpu.csv --python-free <python3.13t> --java <java> --javac <javac> --spring-core <spring-core.jar> --output results/mechanisms_cpu_measurements.json
```

Mỗi lượt so sánh kiểm tra số đơn, số ACK, checksum và loại worker.
Giá trị thời gian phụ thuộc máy và không cần trùng giữa hai lần tái chạy.
Các lần chạy dùng hai warm-up riêng cho từng runtime và năm mẫu. Cả ba
đọc cùng trace. Thứ tự chạy là asyncio, kernel thread, rồi Spring Loom.
Muốn kiểm tra độ ổn định giữa các phiên, lặp lại bộ đo trên máy ít tải nền
và xem độ phân tán của từng mẫu trước khi suy rộng kết luận.
