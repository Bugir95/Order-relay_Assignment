# So sánh ba cơ chế bất đồng bộ của OrderRelay

## Căn cứ và phạm vi

- **Đề CO3007** trong `hk261_dasyn_asspe.pdf` yêu cầu mô phỏng sự kiện rời rạc,
  mô hình hàng đợi, giao tiếp bất đồng bộ, thứ tự nhân quả, verification,
  validation và trình bày theo 10 bước đánh giá.
- **Thư phát hành và tài liệu BkSys** ngày 02–04/11 gồm `hk261_BKsyspeEvsim.pdf`
  và `hk261_spe_BKsyspeEvsim.zip`. Đã đối chiếu byte của cả 10 file
  `bkitevsim/` trong ZIP với `main`; tất cả đều trùng. SHA-256 của ZIP
  là `0cb289389ed6dc10d337b94f87846f22f39496ce18a2225cb663da8cc207db3f`.
  Lớp xử lý timestamp, inbox FIFO và thống kê cuối kỳ ở
  `orderrelay/simulation/`.
- **Thư làm lại 15/11** yêu cầu thực hiện và đánh giá hệ thống bất đồng bộ.
  Nội dung thư ngày 19/11 trong ảnh nhóm bổ sung ba cơ chế bên dưới.
  Dispatcher tuần tự dùng để kiểm chứng mô hình.

| Cơ chế | Hiện thực | Bằng chứng khi chạy |
| --- | --- | --- |
| 1. Event loop một luồng | CPython 3.13t với GIL bật, một asyncio task cho mỗi đơn | Một native thread chạy toàn bộ tác vụ |
| 2. Nhiều kernel thread | Cùng bản CPython 3.13t với GIL tắt, `ThreadPoolExecutor` | Kiểm tra build, trạng thái GIL trước/sau và nhiều native thread |
| 3. Nhiều virtual thread | Java 21 và Spring Framework `VirtualThreadTaskExecutor` | Từng tác vụ kiểm tra `Thread.currentThread().isVirtual()` |

Tài liệu runtime: [CPython free threading](https://docs.python.org/3.13/howto/free-threading-python.html),
[Spring VirtualThreadTaskExecutor](https://docs.spring.io/spring-framework/docs/6.2.6/javadoc-api/org/springframework/core/task/VirtualThreadTaskExecutor.html).

## Quy trình evaluation

1. **Mục tiêu và ranh giới.** Đánh giá tiến trình xử lý đơn qua S1–S6,
   và chi phí chạy cùng workload bằng ba cơ chế. Quy trình dừng ở ACK
   và thông báo, theo [kiến trúc mô hình](ARCHITECTURE.md).
2. **Dịch vụ và kết quả.** Mô hình sinh đơn, xử lý thanh toán, tìm shipper
   và gửi thông báo. S3 hoàn tất tương ứng ACK. Mỗi đơn có thể được
   phân công, bị hủy hoặc còn dở ở cuối kỳ. S6 có thể làm mất thông báo.
3. **Chỉ số.** DES đo hủy, chặn ở từng trạm, utilization và latency theo
   thời gian ảo. Replay đo thời gian thực toàn lượt, orders/s, p95 từ
   lúc phát batch đến ACK và p95 đến lượt phục vụ cuối của từng đơn.
   p95 dùng thứ hạng `ceil(0.95 × n)`. Báo cáo trung vị qua các lần chạy.
4. **Tham số.** Giữ cấu hình trạm, seed, workload, số đơn mỗi batch và
   giới hạn worker/carrier cố định khi so sánh. Đơn trong một batch được
   phát cùng lúc. Batch sau bắt đầu khi batch trước kết thúc.
5. **Yếu tố.** Dùng cơ chế chạy và hai cấu hình tải: chủ yếu chờ timer,
   hoặc chủ yếu tính toán. Worker của Python và mức song song mục tiêu
   của carrier JVM đều đặt bằng 4. Đây là hai điều khiển cấu hình,
   số virtual thread quan sát không phải số carrier.
6. **Kỹ thuật.** DES xác định các lượt phục vụ hoàn tất trong thời gian ảo.
   Replay dùng thứ tự các lượt của từng đơn, thời lượng chờ được scale và
   cùng phép tính số nguyên 32-bit. Chờ là timer mô phỏng I/O. Thời gian
   thực đo cho replay gồm submit, chờ, tính và join theo batch. Khởi động
   tiến trình, đọc CSV, biên dịch và tính bản tóm tắt đứng ngoài khoảng đo.
7. **Workload.** Dùng cấu hình OrderRelay với λ=3 đơn/giây, T=60 giây,
   seed 1000 và xác suất shipper từ chối giả định 20%. Trace giữ những
   lượt hoàn tất và các lượt thử lại đã phục vụ. Profile timer dùng
   hệ số chờ 0,01 và 100 vòng tính mỗi lượt. Profile CPU dùng hệ số chờ 0
   và 30.000 vòng mỗi lượt.
8. **Thiết kế chạy.** Cùng tệp trace trong từng profile cho cả ba cơ chế.
   Batch=16, hai lần làm nóng tiến trình, năm lần đo. Khi rà soát kết quả,
   đối chiếu hash workload, số đơn, số ACK và checksum đầu ra.
9. **Kiểm chứng và validation.** Test DES đối soát bảo toàn đơn, thứ tự
   sự kiện và sáu mô hình hàng đợi độc lập với công thức. Kiểm tra hồi quy
   đối chiếu cả chỉ số cuối kỳ với dispatcher tuần tự. Trace kiểm đếm lượt
   hoàn tất từng trạm trước khi chạy. Ba bản replay phải trả cùng số đơn,
   ACK và checksum. DES cung cấp bằng chứng validation ở mức hành vi mô
   hình dưới đầu vào giả định. Chưa có log sản xuất để xác nhận đầu vào
   hay mức đại diện của tải.
10. **Trình bày.** Dùng [dữ liệu và lệnh tái chạy](results/MECHANISMS.md).
    Khi diễn giải, phân biệt thời gian ảo của DES và thời gian thực của
    replay. Mỗi runtime có công cụ và scheduler khác nhau. Phần chênh
    lệch có thể gồm JIT, runtime, độ phân giải timer và chi phí Spring.

Replay giữ tuyến xử lý của từng đơn. Quyết định nhận/chặn, hàng đợi trạm,
lịch đến và backoff được tính ở DES. Vì vậy throughput/p95 của replay mô
tả chi phí thực thi chính workload đó. Các chỉ số này không dự đoán độ trễ
mạng hay tỷ lệ rớt của ba triển khai dịch vụ chạy thật. Để đánh giá ngoài
phạm vi này cần workload đo thực tế và phép đo trên dịch vụ tương ứng.
