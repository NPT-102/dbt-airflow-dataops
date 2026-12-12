# Deployment Runbook

## 1. Quy trình deploy chuẩn

1. Tạo nhánh từ `develop`: `git checkout develop && git pull && git checkout -b feature/<tên>`.
2. Sửa code, chạy trên máy: `docker compose exec dbt dbt build`, `python -m sqlfluff lint dbt/models`, `python -m black --check airflow/dags`, `python -m flake8 airflow/dags`.
3. Commit theo Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `chore:`...) rồi push.
4. Mở PR vào `develop`. Đợi 4 check bắt buộc xanh: *PR validation*, *Lint Python*, *Lint SQL*, *dbt compile + test*. Đọc comment **dbt build report** do bot đăng.
5. Merge → workflow **Deploy** tự chạy lên **development** (`dev_*`). Kiểm tra Summary.
6. Lên **staging**: mở PR `develop → staging` (tiêu đề ví dụ `chore: promote develop to staging`), merge → deploy target `test` (`test_*`).
7. Phát hành **production**: mở PR `staging → main` (tiêu đề ví dụ `chore: release v1.x`), merge → deploy target `prod` (`prod_*`).
8. Xác nhận: tag `prod-deploy-N` được tạo, commit có comment "✅ Deploy to **production** succeeded", trang GitHub Pages được cập nhật.

## 2. Kiểm tra sau deploy

| Kiểm tra | Ở đâu | Kỳ vọng |
|---|---|---|
| Kết quả workflow | Actions → Deploy → run mới nhất → Summary | `✅ SUCCESS`, dbt run/test không có ERROR |
| Health check | Bước *Post-deployment health check* | 3 bảng gold có số dòng > 0 |
| Lịch sử theo môi trường | Code → Deployments | Lần deploy mới ở đúng môi trường |
| Tag | Code → Tags | `prod-deploy-N` (chỉ production) |
| Docs + lineage | https://npt-102.github.io/dbt-airflow-dataops/ | Cập nhật theo bản production |

## 3. Khi deploy lỗi

| Triệu chứng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| Đỏ ở *Setup SQL Server + dbt* | Tải image / file .bak lỗi mạng, SQL Server chưa sẵn sàng | *Re-run failed jobs* |
| Đỏ ở *Pre-deployment validation* | Lỗi cú pháp Jinja/SQL, ref sai tên | Sửa code, mở PR `fix:` |
| Đỏ ở *dbt run* | SQL lỗi khi chạy | Tải artifact `deploy-logs-*` → xem `deploy-run.log` |
| Đỏ ở *dbt test* | Dữ liệu vi phạm quy tắc | Xem test nào FAIL trong `deploy-test.log`; sửa model hoặc quy tắc |
| Đỏ ở *Post-deployment health check* | Bảng gold rỗng hoặc không tồn tại | Kiểm tra điều kiện lọc ở silver/gold |
| Đỏ ở *Publish dbt docs + lineage* | Chưa bật GitHub Pages | Settings → Pages → Source: *GitHub Actions*, rồi re-run |
| Airflow task vàng (*up_for_retry*) rồi đỏ | Lỗi dbt trong container | Mở log task (từng lần thử), sửa model, Trigger lại DAG |

## 4. Rollback

**Tự động (production):** khi bất kỳ bước nào của deploy trên `main` lỗi, bước *Automatic rollback (production)*
checkout tag `prod-deploy-*` gần nhất rồi chạy lại `dbt deps`, `dbt run`, `dbt test`. Summary ghi `Rolled back to <tag>`.

**Bằng tay:**
1. Actions → **Rollback** → **Run workflow**.
2. `tag`: để trống (bản thành công gần nhất) hoặc nhập, ví dụ `prod-deploy-4`.
3. `target`: `prod`, `test` hoặc `dev` → **Run workflow**.
4. Kiểm tra Summary: `Rollback to <tag> (<target>): success`.

**Sau rollback:** sửa gốc của lỗi trên code (`git revert <sha>` hoặc PR `fix:`), đi lại quy trình ở mục 1.

## 5. Lịch sử và chỉ số

- **Code → Deployments:** lịch sử deploy theo môi trường development / staging / production / github-pages.
- **Actions → Deployment report → Run workflow:** bảng tỉ lệ thành công theo nhánh và 10 lần deploy gần nhất (cũng tự chạy 08:00 thứ Hai).
- **Badges** trong README: trạng thái deploy mới nhất của từng môi trường.
- **Artifacts:** log dbt của mỗi lần deploy được giữ 30 ngày.

## 6. Liên hệ khi sự cố

| Vai trò | Người | Kênh |
|---|---|---|
| Owner pipeline | Nguyễn Phúc Thọ | Zalo nhóm |
| Supporter | Đỗ Duy Đông | Zalo nhóm |