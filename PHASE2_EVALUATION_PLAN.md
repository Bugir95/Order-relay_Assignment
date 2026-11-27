# OrderRelay: kế hoạch kiểm chứng và đánh giá Phase 2

Kế hoạch này dành cho phần mô hình hàng đợi. Phép so sánh asyncio,
kernel thread và virtual thread nằm trong
[tài liệu đánh giá ba cơ chế](MECHANISM_EVALUATION.md).

Tài liệu này dùng cùng mã nguồn trong repo. Nó tách **giả định thiết kế**,
**giá trị lý thuyết của hàng đợi độc lập** và **số liệu mô phỏng đã chạy**.
Không dùng một loại làm bằng chứng cho loại khác.

## 1. Phạm vi mô hình

| Trạm | Thành phần | Mô hình | Sức chứa |
| --- | --- | --- | --- |
| S1 | API gateway | M/M/c | 4 server, hàng chờ không giới hạn trong baseline |
| S2 | Menu cache | M/M/∞ | không phải một server hữu hạn |
| S3 | Order writer | M/M/1 | 1 server, hàng chờ không giới hạn |
| S4 | Payment authorization | M/M/n/n | n server, không có chỗ chờ |
| S5 | Shipper assignment | M/M/c/K | K = c + số chỗ chờ |
| S6 | Notifier | M/M/1/K | K tính cả thông báo đang gửi |

Customer app và shipper app nằm ngoài ranh giới. Không mô phỏng nấu ăn,
giao thức ăn hay thời gian giao hàng. HTTP ACK xảy ra khi S3 hoàn tất;
thông báo được xử lý ở S6 sau đó. S4 có tối đa ba lần thử lại sau lần đầu;
S5 cũng có tối đa ba lần thử lại sau khi shipper từ chối. Đơn bị hủy khi
S4 thất bại hết lượt, S5 đầy, hoặc shipper từ chối hết lượt. S6 đầy chỉ làm
mất thông báo, không hủy đơn.

Các đầu vào baseline lấy từ bản thiết kế nhóm: λ = 3 đơn/giây;
μ(S1..S6) = (2, 3, 5, 1, 0.5, 2.8) lần/giây trên mỗi server;
(c1, n4, c5, K5, K6) = (4, 3, 5, 8, 3). Xác suất shipper từ chối **chưa có
nguồn đo hoặc giá trị được nhóm chốt**, nên mã dùng `p_reject=0` làm đối
chứng. Phải chạy thêm độ nhạy với các giả định được ghi rõ, ví dụ 0.1 và
0.2; không được gọi chúng là tỷ lệ thực tế của shipper.

## 2. Định nghĩa chỉ số trước khi chạy

- **Tỷ lệ hủy đơn** = số đơn hủy / số đơn tạo. Phân biệt với số đơn còn
  đang xử lý lúc dừng mô phỏng (`orders_pending_at_end`).
- **Tỷ lệ từ chối lượt vào trạm** = số lượt bị chặn / tổng lượt đến trạm;
  ở S4 và S5 mẫu số gồm cả lượt thử lại. Đây không phải tỷ lệ hủy đơn.
- **Tỷ lệ mất thông báo** = số lượt bị chặn tại S6 / tổng lượt đến S6.
- **Mức sử dụng server** = tích phân số server bận / (thời gian × số server).
  Đây không phải availability.
- **HTTP response time** = từ lúc tạo đơn đến ACK ở S3. `mean_sojourn` của
  từng trạm = thời gian chờ cộng phục vụ tại trạm của các lượt hoàn tất.
  `mean_notification_delivery_time` = từ lúc tạo đơn đến khi S6 hoàn tất
  với thông báo gửi được; không phải thời gian giao đồ ăn.
- Mỗi biểu đồ ghi rõ chỉ số, đơn vị, mẫu số, cấu hình, thời gian chạy,
  số seed, và trạng thái có hoặc chưa loại warm-up.

## 3. Verification: mô phỏng có chạy đúng không?

Chạy `python -m unittest discover -s tests -v`. Bộ kiểm tra gồm thứ tự sự
kiện vượt mốc 1024 giây, sức chứa K, chuyển đơn từ hàng chờ sang phục vụ,
đối soát `arrivals = admitted + dropped` và
`admitted = completed + in_service + waiting`, độ lặp lại theo seed, và
so sánh sáu hàng đợi **đứng riêng** với công thức steady-state. Các ca
async kiểm tra thêm thứ tự và số lần xử lý sự kiện cùng timestamp, việc
truyền lỗi từ LP, và đối chiếu chỉ số với dispatcher tuần tự đến hết kỳ.

Kiểm tra thủ công thêm các ca: S4 đầy rồi thử lại đúng số lượt;
S5 đầy hủy đúng một đơn; shipper từ chối rồi thử lại/hết lượt; S6 đầy mất
thông báo nhưng không đổi trạng thái đơn. Ghi đầu vào, seed, kết quả mong đợi,
kết quả thực tế và người kiểm tra. Không dùng smoke test làm toàn bộ bằng
chứng verification.

Các công thức M/M/* giả định dòng đến Poisson và thời gian phục vụ mũ cho
**một trạm độc lập**. Dòng đến S4–S6 trong mạng OrderRelay chịu ảnh hưởng
của chặn, thử lại và nhánh hủy, nên bảng lý thuyết từng trạm trong bản
thiết kế không phải kết quả kỳ vọng chính xác của cả mạng.

## 4. Validation: giả định có giống hệ thống định nghiên cứu không?

Nhóm cần xác nhận hoặc nêu nguồn cho λ, từng μ, số server, sức chứa,
`p_reject`, backoff 0.1 giây, số lượt thử lại, quy tắc ACK và việc gửi
thông báo cho cả đơn hủy. Nếu không có log thực tế, ghi rõ đây là **kịch
bản giả định** và chạy phân tích độ nhạy. Kiểm tra đơn vị là đơn/giây xuyên
suốt; 3 đơn/giây khác 3 đơn/phút 180 lần.

Đối chiếu hành vi với mục tiêu: vì không mô phỏng nấu/giao hàng, không
đánh giá “end-to-end delivery time”. S1 có hàng chờ vô hạn theo bảng
baseline, khác câu ghi “S1 không có queue” trong bản nháp; cần nhóm chốt.

## 5. Thí nghiệm và dữ liệu

Mỗi cấu hình chạy 10 seed độc lập, cùng danh sách seed giữa các cấu hình
để so sánh ghép cặp. Bộ phát đơn dùng luồng RNG riêng, nên cùng seed tạo
cùng chuỗi thời điểm đến; các lượt phục vụ ở trạm có thể dùng số lần rút
ngẫu nhiên khác nhau khi cấu hình thay đổi.

1. **Baseline:** một cấu hình, 10 seed.
2. **Sàng lọc 2^4:** n4 ∈ {3,5}, c5 ∈ {5,7}, w5 ∈ {3,5}, K6 ∈ {3,5};
   K5 = c5 + w5. Tổng 16 cấu hình × 10 seed.
3. **Tinh chỉnh có điều kiện:** nếu sàng lọc cho thấy cần mở rộng S4,
   cố định n4=5 rồi xét c5 ∈ {5,6,7}, w5 ∈ {3,4,5}, K6 ∈ {3,4,5};
   tổng 27 cấu hình × 10 seed. Không gọi n4=5 là phương án tối ưu trước
   khi xem số liệu và chi phí.
4. **Độ nhạy workload:** chạy thêm λ thấp/cao và `p_reject` khác 0;
   ghi từng giá trị là giả định hoặc số đo có nguồn.

Ví dụ lệnh chạy từ thư mục gốc (Windows hay Linux):

```text
python -m orderrelay.experiments.run --design baseline --dispatcher async --replications 10 --seed 1000 --end-time 2000 --output results/baseline_raw.json
python -m orderrelay.experiments.run --design screening --dispatcher async --replications 10 --seed 1000 --end-time 1000 --output results/screening_raw.json
python -m orderrelay.experiments.summarize results/screening_raw.json --output results/screening_summary.csv
```

`summarize` lấy từng chỉ số từ JSON gốc, tính trung bình, độ lệch chuẩn mẫu
và CI 95% theo Student-t với 10 seed. Chênh lệch ghép cặp được tính theo
từng seed so với cấu hình baseline trong cùng tệp, nếu có. CI của trung bình là
`mean ± 2.262157 × sample_sd / √10`. Không suy diễn lợi ích nếu CI của
chênh lệch chứa 0. Xem thêm số sự kiện và số đơn đang xử lý tại điểm dừng.

**Giới hạn hiện tại:** mã chưa cắt giai đoạn khởi động (warm-up) và chưa
đảm bảo đơn tạo sát thời điểm dừng đã hoàn tất. Các tệp trong `results/`
được đặt tên `exploratory_*` vì gồm toàn bộ khoảng 0..end_time. Không
dùng chúng như kết quả steady-state cuối cùng. Nhóm phải chọn warm-up từ
đồ thị hội tụ hoặc chạy dài hơn và chứng minh ảnh hưởng biên là nhỏ, rồi
chạy lại; không tự ấn định 100 giây chỉ vì bản nháp ghi vậy.

## 6. Trình bày và báo cáo

Báo cáo Phase 2 cần có mô tả kiến trúc/lớp, workload, thiết kế thí nghiệm,
verification, validation, bảng dữ liệu thô hoặc đường dẫn dữ liệu, cách
tính thống kê, biểu đồ, diễn giải điểm nghẽn, giới hạn và hướng dẫn chạy.
Sơ đồ khớp với mã hiện tại có trong `ARCHITECTURE.md`; nhóm cần xác nhận
các giả định nghiệp vụ trước khi đưa sơ đồ vào báo cáo cuối.
Biểu đồ cột phù hợp cho mức server rời rạc; biểu đồ đường phù hợp khi quét
λ. Thanh sai số phải ghi rõ là CI 95% của 10 lần chạy. Đặt trục, đơn vị và
chú giải trung thực; không có quy tắc mọi biểu đồ đều phải bắt đầu tại 0.

Sửa các câu trong bản nháp trước khi nộp:

- Không gọi utilization là availability hay tỷ lệ chặn trạm là tỷ lệ mất
  khách hàng/đơn.
- Không nói S6 (c6=1) được tăng lên 7 server; thông số được thay ở S5 là
  c5. Không dùng lẫn ký hiệu trạm S1–S6 với mã tin nhắn M1–M7.
- Không nêu “chỉ phương án X đạt mục tiêu”, “điểm gãy” hoặc tỷ lệ hủy khi
  cao điểm trước khi có lần chạy và CI tương ứng.
- Không vẽ thời gian giao hàng khi mô hình chỉ đo ACK và thông báo.
- Không dùng bảng lý thuyết của mạng không retry để kiểm chứng mạng có
  retry. Dùng hàng đợi độc lập và đối soát sự kiện cho verification.

Đầu ra của simulator, phép tính thống kê và nhận định của nhóm nên lưu
thành ba lớp riêng, để người khác có thể tái chạy và kiểm tra kết luận.
