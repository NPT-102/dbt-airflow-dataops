# Video demo DataOps — phụ đề tiếng Việt

Bản quay ngày 19/12/2026, thời lượng **09:21**, 1920×1080, 10 fps. Phụ đề tiếng Việt được gắn trực tiếp vào hình; video không có luồng âm thanh.

- [Xem video MP4](output/demo_dataops_vi.mp4)
- [Phụ đề SRT để chỉnh sửa](output/demo_dataops_vi.srt)
- [Timeline và thông tin kỹ thuật](output/timeline.json)

## Mốc nội dung

- **00:00** — GIỚI THIỆU & KIẾN TRÚC
- **00:40** — THÊM CHỈ SỐ GIÁ TRỊ TRUNG BÌNH MỖI ĐƠN
- **01:27** — AIRFLOW · CHẠY PIPELINE TỪ ĐẦU ĐẾN CUỐI
- **03:32** — MỞ PULL REQUEST · CI CHẶN LỖI
- **04:36** — SỬA LỖI · CHẠY LẠI CI
- **05:40** — TRIỂN KHAI DEVELOPMENT → STAGING → PRODUCTION
- **07:48** — TÀI LIỆU & LINEAGE SAU KHI DEPLOY
- **08:34** — ROLLBACK · KHÔI PHỤC PHIÊN BẢN TRƯỚC
- **09:11** — HOÀN TẤT DEMO DATAOPS

## Bằng chứng chạy thật

Thay đổi thêm `avg_order_value` vào `gld_sales_summary`, bổ sung hai test và cập nhật README. CI commit đầu bắt 5 lỗi CP01/CP03 ở dòng 19; sau khi sửa bằng sqlfluff, CI build thành công 9 model và 78/78 test. Airflow chạy thành công đủ 9 task trên AdventureWorks2014; ngày 2014-03-19 trả về 84 đơn, doanh thu 69.275,24 và `avg_order_value` khoảng 824,71.

- [PR thêm chỉ số và sửa lỗi CI (#22)](https://github.com/NPT-102/dbt-airflow-dataops/pull/22)
- [CI bắt lỗi SQL cố ý](https://github.com/NPT-102/dbt-airflow-dataops/actions/runs/50456305924)
- [CI đạt 78/78 test](https://github.com/NPT-102/dbt-airflow-dataops/actions/runs/50456471106)
- [Deploy development](https://github.com/NPT-102/dbt-airflow-dataops/actions/runs/50456795470)
- [PR promote staging (#23)](https://github.com/NPT-102/dbt-airflow-dataops/pull/23)
- [Deploy staging](https://github.com/NPT-102/dbt-airflow-dataops/actions/runs/50457187476)
- [PR phát hành v1.3 (#24)](https://github.com/NPT-102/dbt-airflow-dataops/pull/24)
- [CI trước khi phát hành production](https://github.com/NPT-102/dbt-airflow-dataops/actions/runs/50457416572)
- [Deploy production và xuất bản dbt docs](https://github.com/NPT-102/dbt-airflow-dataops/actions/runs/50457641417)
- [PR đồng bộ main về develop (#25)](https://github.com/NPT-102/dbt-airflow-dataops/pull/25)
- [Rollback minh họa về prod-deploy-17](https://github.com/NPT-102/dbt-airflow-dataops/actions/runs/50457861432)
- [dbt docs và lineage production](https://npt-102.github.io/dbt-airflow-dataops/)
- [Deploy development sau đồng bộ main](https://github.com/NPT-102/dbt-airflow-dataops/actions/runs/50457964812)
- [Khôi phục lại prod-deploy-21 sau demo](https://github.com/NPT-102/dbt-airflow-dataops/actions/runs/50458014005)

Thông báo Slack được minh họa bằng trạng thái bước `Slack notification` trong lượt deploy thực tế. Không quay giao diện kênh Slack. Các đoạn chờ CI và deploy được cắt; thời gian thực thi gốc vẫn xem được tại các liên kết trên.

Sau demo, workflow đã khôi phục bản mới và đồng bộ main về develop. Thư mục làm việc chính giữ nhánh `docs/deliverables`; thay đổi feature được thực hiện ở worktree riêng.
