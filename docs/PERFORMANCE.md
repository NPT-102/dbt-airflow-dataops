# Performance Optimization (benchmark)

## 1. Câu hỏi

Có đáng để materialize Silver/Gold thành **bảng columnstore** thay vì để tất cả là **view** không?

## 2. Cách đo

Script: [`scripts/benchmark_gold.py`](../scripts/benchmark_gold.py). Chạy trong container dbt:

```powershell
Get-Content scripts\benchmark_gold.py | docker compose exec -T dbt python - dev
```

Mỗi câu hỏi báo cáo được trả lời theo 4 cách:

| Cách | Ý nghĩa |
|---|---|
| `views` | Tính trực tiếp từ các view Bronze (như khi không materialize gì) |
| `rowstore` | Từ bản sao rowstore (heap) của bảng fact Silver |
| `columnstore` | Từ bảng Silver như dbt tạo ra (clustered columnstore) |
| `gold` | Từ bảng Gold đã tổng hợp sẵn (columnstore) |

Mỗi truy vấn chạy 3 lần khởi động rồi đo **15 lần, lấy trung vị**; *logical reads* lấy từ `SET STATISTICS IO`.
Máy đo: Intel Core i9-13900HX, RAM 32 GB, SQL Server 2019 trong Docker Desktop (WSL2), dữ liệu fact 121,317 dòng.

## 3. Kết quả

<!-- Dán bảng do script in ra vào đây -->

| Query | Cách đọc | Thời gian (ms) | Logical reads |
|---|---|---:|---:|
| Q1 Doanh thu theo tháng và kênh | views | 99.2 | 1,935 |
| Q1 Doanh thu theo tháng và kênh | rowstore | 74.6 | 2,494 |
| Q1 Doanh thu theo tháng và kênh | columnstore | 100.6 | 113 |
| Q1 Doanh thu theo tháng và kênh | gold | 2.2 | 10 |
| Q2 Top 10 khách hàng theo doanh thu | views | 87.2 | 1,426 |
| Q2 Top 10 khách hàng theo doanh thu | rowstore | 47.4 | 2,494 |
| Q2 Top 10 khách hàng theo doanh thu | columnstore | 62.8 | 109 |
| Q2 Top 10 khách hàng theo doanh thu | gold | 4.0 | 19 |
| Q3 Top 10 sản phẩm theo lợi nhuận | views | 66.5 | 1,261 |
| Q3 Top 10 sản phẩm theo lợi nhuận | rowstore | 49.6 | 2,498 |
| Q3 Top 10 sản phẩm theo lợi nhuận | columnstore | 43.0 | 40 |
| Q3 Top 10 sản phẩm theo lợi nhuận | gold | 1.4 | 4 |

| Lưu trữ bảng fact (121,317 dòng) | Dung lượng (KB) |
|---|---:|
| rowstore (heap) | 19,976 |
| clustered columnstore | 2,952 |
| Tiết kiệm | 85% |

### Đo lại sau khi `slvr_sales_orders` nối thêm bronze products và customers (12/12/2026)

Bảng Silver có thêm 4 cột (`customer_type`, `product_name`, `subcategory_name`, `category_id`, từ 20 lên 24 cột),
số dòng không đổi. Cùng máy, cùng script:

| Query | Cách đọc | Thời gian (ms) | Logical reads |
|---|---|---:|---:|
| Q1 Doanh thu theo tháng và kênh | views | 83.6 | 1,935 |
| Q1 Doanh thu theo tháng và kênh | rowstore | 63.9 | 3,731 |
| Q1 Doanh thu theo tháng và kênh | columnstore | 85.2 | 103 |
| Q1 Doanh thu theo tháng và kênh | gold | 2.5 | 10 |
| Q2 Top 10 khách hàng theo doanh thu | views | 74.0 | 1,426 |
| Q2 Top 10 khách hàng theo doanh thu | rowstore | 44.8 | 3,731 |
| Q2 Top 10 khách hàng theo doanh thu | columnstore | 49.5 | 103 |
| Q2 Top 10 khách hàng theo doanh thu | gold | 4.4 | 19 |
| Q3 Top 10 sản phẩm theo lợi nhuận | views | 58.1 | 1,261 |
| Q3 Top 10 sản phẩm theo lợi nhuận | rowstore | 43.5 | 3,735 |
| Q3 Top 10 sản phẩm theo lợi nhuận | columnstore | 33.8 | 30 |
| Q3 Top 10 sản phẩm theo lợi nhuận | gold | 1.8 | 4 |

| Lưu trữ bảng fact (121,317 dòng) | Dung lượng (KB) |
|---|---:|
| rowstore (heap) | 29,896 |
| clustered columnstore | 2,888 |
| Tiết kiệm | 90% |

Bảng rộng hơn làm rowstore phải đọc nhiều trang hơn (2,494 → 3,731) vì mỗi lần đọc lấy cả dòng,
còn columnstore chỉ đọc các cột truy vấn cần nên số trang gần như không đổi (113 → 103, 40 → 30).

## 4. Nhận xét

1. **Gold tổng hợp sẵn là tối ưu lớn nhất:** các câu hỏi báo cáo nhanh hơn **trên 15 lần** so với tính từ view
   (các lần đo trên máy này: 17–47 lần; vd Q1: 99 ms → 2.2 ms) và đọc ít hơn **~75–300 lần** trang dữ liệu. Đây là lý do tầng Gold là `table`.
2. **Columnstore giảm I/O rất mạnh:** cùng một truy vấn trên bảng fact, columnstore đọc **~20–60 lần ít trang hơn**
   rowstore (vd 113 so với 2,494), sau khi bảng rộng thêm 4 cột là **~36–125 lần** (103 so với 3,731),
   và bảng nhỏ hơn **85–90%** nhờ nén theo cột. Bảng càng rộng, lợi thế của columnstore càng lớn.
3. **Thời gian rowstore và columnstore còn gần nhau** vì dữ liệu chỉ ~121 nghìn dòng và nằm hết trong RAM;
   khi dữ liệu lớn hơn bộ nhớ, số trang phải đọc (logical/physical reads) quyết định tốc độ, nên lợi thế columnstore sẽ rõ hơn.
4. dbt-sqlserver tạo clustered columnstore cho mọi `table` theo mặc định; nhóm ghi rõ `as_columnstore=true`
   trong 3 model gold để quyết định này hiển thị trong code và có benchmark đi kèm.

## 5. Lặp lại phép đo

Kết quả có thể khác nhau giữa các máy. Chạy lại script, dán bảng mới vào mục 3 và cập nhật mục "Máy đo".
