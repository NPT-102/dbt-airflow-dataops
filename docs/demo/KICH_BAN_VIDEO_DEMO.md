# Kịch bản video demo (bonus +5)

Đề yêu cầu: video **5–10 phút**, cho thấy pipeline chạy **từ đầu đến cuối**, giải thích **các thành phần chính**, và minh họa **quy trình CI/CD**.

**Ý tưởng của video:** một thay đổi thật, nhỏ, đi hết toàn bộ quy trình, rồi phát hành thành bản **v1.3**. Thay đổi là thêm chỉ số `avg_order_value` (giá trị trung bình mỗi đơn trong ngày) vào bảng Gold `gld_sales_summary`. Thứ tự:

1. Code trên nhánh feature.
2. Chạy cả pipeline trên máy bằng Airflow.
3. Mở PR: CI **chặn** một lỗi cố ý.
4. Sửa lỗi, CI xanh.
5. Deploy development → staging → production.
6. Docs và Slack.
7. Rollback.

**Thời lượng dự kiến sau khi cắt: khoảng 9 phút 20 giây** (tổng các cảnh dưới đây). Nếu bản ghép vượt 10 phút, tua nhanh đoạn chờ trong Airflow và Actions.

**Đã chạy thử trước:**

| Kiểm tra | Kết quả |
|---|---|
| `dbt build` với thay đổi, trên dữ liệu thật | **PASS=87** (9 model + 78 test) |
| `sqlfluff lint` bản có lỗi cố ý | 5 lỗi CP01/CP03 ở dòng 19 |
| `sqlfluff fix` | Tự sửa xong, file sau khi sửa giống hệt bản đúng |
| Ngày 2014-03-19 | 84 đơn, doanh thu 69,275.24, `avg_order_value` = 824.71 |

Gói file nằm ở `C:\tmp\dataops_dbt_airflow\demo\repo\`, gồm 3 file sẽ chép vào repo:

| File | Nội dung |
|---|---|
| `dbt\models\gold\gld_sales_summary.sql` | Thêm 1 dòng tính `avg_order_value`, **cố ý viết in hoa** để CI bắt lỗi |
| `dbt\models\gold\schema.yml` | Mô tả cột mới và 2 test `not_null`, `positive_value` |
| `README.md` | Cập nhật số test 76 → 78, PASS=85 → 87, mô tả bảng |

---

## 0. Chuẩn bị (không quay)

1. **Docker Desktop:** đang chạy, đủ 5 container ở trạng thái Up (kiểm tra bằng `docker compose ps`).
2. **VS Code:**
   - Mở `C:\Projects\dbt_airflow_project`, đang ở nhánh `develop` và sạch (kiểm tra bằng `git status`).
   - Mở Terminal PowerShell ở thư mục repo.
   - Tăng cỡ chữ terminal cho dễ đọc khi quay: Ctrl+Shift+P → "Terminal: Increase font size" vài lần.
3. **Trình duyệt:** một cửa sổ riêng chỉ có 4 tab. Ẩn thanh bookmark (Ctrl+Shift+B). Zoom 110–125% để chữ đọc rõ trên video.
   1. `https://github.com/NPT-102/dbt-airflow-dataops` (trang chủ repo)
   2. `http://localhost:8080` (Airflow, **đăng nhập sẵn** để không phải gõ mật khẩu khi quay)
   3. Slack, kênh **#all-dataops-alerts**
   4. `https://npt-102.github.io/dbt-airflow-dataops/`
4. **Tắt thông báo Windows** (Do not disturb) và các app chat, để không có popup lọt vào video.
5. **Không để những thứ sau xuất hiện trong video:**
   - Trang Settings → Secrets của repo.
   - Trang cấu hình app Slack, vì có URL webhook.
   - Email và các tab cá nhân.
   - Lệnh `git log` đầy đủ, vì nó in email commit. Nếu cần thì dùng `git log --oneline`.
6. **Cách quay:**
   - Mỗi cảnh bấm **Start Recording** trong OBS, xong cảnh bấm **Stop Recording**.
   - Lúc chờ CI hay Deploy chạy (1–2 phút) thì **dừng quay**, chạy xong mới quay tiếp.
   - Nói trực tiếp trong lúc làm. Câu trong khung trích dẫn là lời gợi ý, không cần đọc y nguyên.
   - Quay xong, ghép **các file video theo thứ tự cảnh**, cắt đoạn thừa và tua nhanh đoạn chờ nếu còn.

---

## Cảnh 1. Giới thiệu và kiến trúc (khoảng 50 giây)

**Màn hình:** tab 1, trang chủ repo trên GitHub, phần README.

**Thao tác:**
1. ▶ **Start Recording.**
2. Đưa chuột lên 4 badge ở đầu README.
3. Cuộn xuống mục **2. Kiến trúc**, dừng ở hình kiến trúc.

**Lời nói:**
> Em là Nguyễn Phúc Thọ, MSSV 23127123. Đây là video demo pipeline DataOps cho dữ liệu bán hàng AdventureWorks2014.
> Bốn badge trên cùng là trạng thái CI và deploy cho ba môi trường development, staging, production, hiện đều passing.
> Kiến trúc có hai phần. Trên máy dev, Docker Compose chạy năm service: SQL Server chứa AdventureWorks, Postgres lưu metadata cho Airflow, Airflow webserver và scheduler, và một container dbt. dbt biến đổi dữ liệu qua ba tầng Bronze, Silver, Gold; Airflow điều phối chạy hằng ngày.
> Trên GitHub, mọi thay đổi đi qua pull request. CI chạy 4 check bắt buộc, rồi GitHub Actions deploy lần lượt lên ba môi trường, gắn tag để rollback, xuất bản tài liệu lên GitHub Pages và báo về Slack.
> Trong video này em đưa một thay đổi thật đi hết quy trình đó.

⏹ **Stop Recording.**

---

## Cảnh 2. Tạo thay đổi trên nhánh feature (khoảng 50 giây)

**Màn hình:** VS Code, terminal PowerShell.

▶ **Start Recording**, rồi gõ lần lượt:

```powershell
git switch develop
```

```powershell
git pull
```

```powershell
git switch -c feature/gold-avg-order-value
```

```powershell
Copy-Item -Recurse -Force C:\tmp\dataops_dbt_airflow\demo\repo\* .
```

```powershell
git status --short
```

**Kết quả đúng:** `git status --short` liệt kê đúng 3 file ` M`: `README.md`, `dbt/models/gold/gld_sales_summary.sql`, `dbt/models/gold/schema.yml`.

**Thao tác tiếp:**
1. Bấm biểu tượng **Source Control** ở thanh bên trái (Ctrl+Shift+G).
2. Bấm vào `gld_sales_summary.sql` để mở diff. Dòng mới màu xanh là dòng 19.
3. Bấm vào `schema.yml`: thấy cột `avg_order_value` có mô tả và 2 test.

**Lời nói:**
> Yêu cầu nghiệp vụ là thêm giá trị trung bình mỗi đơn hàng theo ngày vào bảng Gold `gld_sales_summary`. Em tạo nhánh feature từ develop.
> Thay đổi gồm một dòng SQL, bằng tổng doanh thu chia số đơn khác nhau trong ngày. Trong schema.yml em thêm mô tả cột và hai test: không được null, và phải lớn hơn 0. README cập nhật số test từ 76 lên 78.
> Ở dòng SQL này em cố ý viết từ khóa in hoa, sai quy ước của dự án, để lát nữa xem CI có chặn được không.

⏹ **Stop Recording.**

---

## Cảnh 3. Chạy cả pipeline trên máy bằng Airflow (khoảng 1 phút 30 giây)

**Màn hình:** tab 2, Airflow.

**Thao tác:**
1. ▶ **Start Recording.**
2. Ở danh sách DAGs, bấm vào **dbt_transform**.
3. Bấm nút ▶ ở góc phải trên. Nếu hiện menu thì chọn **Trigger DAG**.
4. Bấm tab **Graph** để thấy các task chạy lần lượt và chuyển sang màu xanh. Cả lượt chạy mất khoảng 80 giây; cứ để quay, khi dựng sẽ tua nhanh đoạn này.
5. Khi mọi task xanh, quay lại tab **Grid**.
   - Bấm mũi tên cạnh dòng nhóm **gold** để mở nhóm.
   - Bấm ô của task **test** ở cột lượt chạy mới nhất (cột ngoài cùng bên phải).
   - Bấm tab **Logs**.
6. Cuộn tới các dòng `PASS not_null_gld_sales_summary_avg_order_value` và `PASS positive_value_gld_sales_summary_avg_order_value`.

**Lời nói:**
> Trước khi mở pull request, em chạy toàn bộ pipeline trên máy bằng Airflow. DAG `dbt_transform` có 9 task: cài package, kiểm tra độ mới của nguồn, rồi mỗi tầng Bronze, Silver, Gold một cặp run và test, cuối cùng sinh tài liệu.
> Test của tầng nào lỗi thì tầng sau không chạy. Mỗi task thử lại 2 lần, cách nhau 2 phút, và hết lượt thử thì báo về Slack.
> Pipeline chạy xong, tất cả màu xanh. Trong log test của tầng Gold có hai test mới cho cột `avg_order_value`, đều PASS.

**Sang VS Code, gõ trong terminal:**

```powershell
docker compose exec dbt dbt show --inline "select order_date, total_orders, total_revenue, avg_order_value from {{ ref('gld_sales_summary') }} where order_date = '2014-03-19'"
```

**Kết quả đúng:** 1 dòng, `84 | 69,275.24 | 824.705…`.

**Lời nói:**
> Kiểm tra dữ liệu trong môi trường dev: ngày 19/3/2014 có 84 đơn, doanh thu 69 nghìn 275, chia ra đúng 824,7 mỗi đơn.

⏹ **Stop Recording.**

---

## Cảnh 4. Pull request: CI chặn lỗi (khoảng 1 phút)

**Màn hình:** VS Code terminal, sau đó GitHub.

▶ **Start Recording**, rồi gõ:

```powershell
git add -A
```

```powershell
git commit -m "feat(gold): add avg_order_value to daily sales summary"
```

```powershell
git push -u origin feature/gold-avg-order-value
```

**Thao tác trên GitHub (tab 1):**
1. Tải lại trang (F5). Bấm nút xanh **Compare & pull request** trên dải vàng.
2. ⚠️ **Đổi base sang `develop`.** Repo để mặc định là `main`: bấm ô **base: main** → chọn **develop**.
3. Tiêu đề tự điền là `feat(gold): add avg_order_value to daily sales summary`. Giữ nguyên.
4. Bấm **Create pull request**.

⏹ **Stop Recording** và chờ khoảng 1 phút, đến khi check **Lint SQL** báo đỏ. Check `dbt compile + test` sẽ bị bỏ qua (Skipped) vì nó chỉ chạy khi lint đạt.

▶ **Start Recording**, rồi:
1. Cuộn xuống khung checks của PR: **Lint SQL (sqlfluff)** có dấu ✗. Bấm **Details** của nó.
2. Trong log, chỉ vào các dòng `L: 19 | ... | CP03 | Function names must be lower case.` và `CP01 | Keywords must be lower case.`
3. Quay lại tab **Conversation** của PR. Chỉ vào chữ **Merging is blocked** và nút Merge đang bị khóa.

**Lời nói:**
> Em đẩy nhánh lên và mở pull request vào develop. Tiêu đề phải theo Conventional Commits, có check PR validation kiểm tra việc này.
> Check Lint SQL báo đỏ: sqlfluff tìm thấy 5 lỗi viết hoa ở dòng 19, đúng dòng em cố ý viết sai. Job dbt không chạy vì nó phụ thuộc vào hai job lint.
> Bốn check này được đặt là bắt buộc bằng branch protection, nên khi có một check đỏ thì nút Merge bị khóa. Code sai quy ước không vào được develop.

⏹ **Stop Recording.**

---

## Cảnh 5. Sửa lỗi, CI xanh, merge (khoảng 1 phút)

**Màn hình:** VS Code terminal.

▶ **Start Recording**, rồi gõ:

```powershell
.venv\Scripts\python -m sqlfluff lint dbt/models
```

Thấy 5 lỗi giống trên CI. Tiếp:

```powershell
.venv\Scripts\python -m sqlfluff fix dbt/models/gold/gld_sales_summary.sql
```

```powershell
.venv\Scripts\python -m sqlfluff lint dbt/models
```

Lần lint thứ hai phải ra `All Finished!` và không còn lỗi. Tiếp:

```powershell
git commit -am "style(gold): lowercase sql keywords in avg_order_value"
```

```powershell
git push
```

⏹ **Stop Recording** và chờ khoảng 2 phút, đến khi PR có đủ dấu ✓ xanh.

▶ **Start Recording**, rồi trên trang PR:
1. Cuộn qua khung checks: **All checks have passed**.
2. Chỉ vào comment của bot **github-actions**: bảng 9 model success, **Tests: 78/78 pass**.
3. Bấm **Merge pull request** → **Confirm merge**.

**Lời nói:**
> Em chạy lại sqlfluff trên máy, thấy đúng 5 lỗi như CI. Lệnh `sqlfluff fix` tự sửa, lint lại thì sạch. Em commit và đẩy lên.
> Lần này cả 4 check xanh. Bot của CI đọc kết quả dbt build và comment vào PR: 9 model thành công, 78 trên 78 test đạt, chạy trên một SQL Server tạm có AdventureWorks. Giờ mới merge được.

⏹ **Stop Recording.**

---

## Cảnh 6. Deploy lên ba môi trường (khoảng 2 phút 15 giây)

Phần này có 3 lần chờ, mỗi lần khoảng 1–2 phút. Lúc chờ thì dừng quay.

### 6a. Development

1. Merge xong, bấm tab **Actions** của repo. Lượt chạy **Deploy** trên nhánh `develop` đang chạy. Chờ (không quay) đến khi xanh.
2. ▶ **Start Recording.** Bấm vào lượt Deploy đó. Cuộn xuống phần **Summary**: Environment development, target dev.

> Merge vào develop thì Deploy tự chạy lên môi trường development: kiểm tra trước, chạy dbt run, dbt test, rồi health check bảng Gold sau khi deploy.

### 6b. Staging

1. Bấm tab **Pull requests** → **New pull request**. Chọn **base: staging**, **compare: develop** → **Create pull request**.
2. Sửa tiêu đề thành `chore: promote develop to staging` → **Create pull request**.

   ⚠️ **Sửa tiêu đề trước khi bấm Create.** Để tiêu đề mặc định là PR validation đỏ, giống PR #14 lần trước.
3. ⏹ Dừng quay, chờ CI xanh (khoảng 2 phút). ▶ Quay tiếp: **Merge pull request** → **Confirm merge**.
4. ⏹ Dừng quay, chờ Deploy trên `staging` xanh. ▶ Quay tiếp: mở lượt Deploy đó, chỉ vào **Environment staging, target test**.

> Bản thử được đưa lên staging bằng một pull request từ develop. Staging dùng target test, với schema riêng.

### 6c. Production

1. **New pull request**: chọn **base: main**, **compare: staging**. Tiêu đề `chore: release v1.3` → **Create pull request**.
2. ⏹ Dừng quay, chờ CI xanh. ▶ Quay tiếp: **Merge pull request** → **Confirm merge**.
3. ⏹ Dừng quay, chờ Deploy trên `main` xanh, cả **2 job**. ▶ Quay tiếp, mở lượt Deploy đó:
   - Chỉ vào 2 job: **Deploy to production** và **Publish dbt docs + lineage**.
   - Cuộn tới **Summary**: Environment production, target prod, **Rolled back to: none**.
4. Bấm tab **Code** → bấm số **Tags** (hoặc vào `.../tags`). Chỉ vào tag mới nhất **prod-deploy-N**, rất có thể là `prod-deploy-21`.

> Phát hành bản v1.3 bằng pull request từ staging vào main. Deploy production có hai job: job đầu deploy và kiểm tra; job thứ hai chỉ chạy khi job đầu đạt, rồi xuất bản tài liệu dbt lên GitHub Pages.
> Deploy thành công thì workflow gắn tag `prod-deploy` kèm số lượt chạy. Tag này là mốc để rollback. Bản nào lỗi thì không được gắn tag.

⏹ **Stop Recording.**

---

## Cảnh 7. Tài liệu và thông báo (khoảng 50 giây)

▶ **Start Recording**, rồi:

1. **Tab 4, Pages:** tải lại trang (F5).
   - Cây bên trái: **Projects → dbt_sqlserver_project → models → gold → gld_sales_summary**.
   - Bấm tab **Columns**, chỉ vào **avg_order_value** và dòng mô tả.
   - Bấm nút lineage (biểu tượng ở góc phải dưới) để thấy `gld_sales_summary` đi từ `slvr_sales_orders`.
2. **Tab 3, Slack** kênh **#all-dataops-alerts:** chỉ vào 3 tin mới nhất: **Deploy dev**, **Deploy test**, **Deploy prod: success**.

**Lời nói:**
> Tài liệu trên GitHub Pages được sinh lại sau mỗi lần deploy production, nên cột mới đã có mô tả ở đây. Lineage cho thấy bảng Gold này lấy từ bảng Silver, và Silver nối ba model Bronze.
> Mỗi lần deploy đều báo về kênh Slack, kèm đường dẫn tới lượt chạy. Khi một task Airflow hết lượt thử, tin báo lỗi cũng về kênh này.

⏹ **Stop Recording.**

---

## Cảnh 8. Rollback (khoảng 45 giây)

1. **Tab 1:** **Actions** → bên trái chọn workflow **Rollback** → bấm **Run workflow** ▾.
   - Ô **tag**: gõ `prod-deploy-17` (bản v1.2).
   - Ô **dbt target**: `prod`.
   - Bấm nút xanh **Run workflow**.
2. ⏹ Dừng quay, chờ xanh (khoảng 1,5 phút).
3. ▶ Quay tiếp: mở lượt Rollback đó.
   - Ở dòng tiêu đề của Summary, chỉ vào **Rollback to `prod-deploy-17` (prod): success**.
   - Mở job → bước **Resolve tag**, chỉ vào dòng `Checked out prod-deploy-17 (f90fc6a)`.

**Lời nói:**
> Nếu bản v1.3 có vấn đề, chỉ cần chạy workflow Rollback với tag của bản trước. Workflow checkout đúng commit đó, dựng lại bảng và chạy lại toàn bộ test.
> Còn khi chính lượt deploy production bị lỗi ở bước kiểm tra, workflow tự quay về tag gần nhất mà không cần ai bấm. Trường hợp này em đã demo trong lần quay trước.

⏹ **Stop Recording.**

---

## Cảnh 9. Kết (khoảng 20 giây)

▶ **Start Recording**, quay lại README trên GitHub, phần badge.

> Tóm lại: một thay đổi đi từ nhánh feature, chạy thử bằng Airflow trên máy, qua CI chặn lỗi, rồi qua development, staging, production, có tài liệu, thông báo và rollback. Em cảm ơn thầy đã xem.

⏹ **Stop Recording.**

---

## Sau khi quay (không cần quay)

1. **Đưa production về v1.3:**
   - **Actions** → **Rollback** → **Run workflow**.
   - Ô tag: `prod-deploy-21` (tag mới của v1.3; nếu số khác thì dùng đúng số ở Cảnh 6c). Target `prod` → **Run workflow**.
   - Bước này không tạo tag mới.
2. **Đồng bộ main về develop** (giống PR #17 và #21):
   - **New pull request**: base **develop**, compare **main**.
   - Tiêu đề `chore: sync main into develop`.
   - **Create pull request** → chờ CI xanh → **Merge pull request**.
3. **Trên máy:**

   ```powershell
   git switch develop
   ```

   ```powershell
   git pull
   ```

4. **Dựng video:** ghép các file OBS theo thứ tự quay, cắt đoạn thừa, xem lại từng đoạn để chắc không lộ thông tin riêng, rồi cập nhật báo cáo.

## Nếu có sự cố

| Tình huống | Cách xử lý |
|---|---|
| CI hoặc Deploy đỏ ở bước cài gói (`packages.microsoft.com` 403) | Lỗi mạng của GitHub, đã gặp ở CI #21. Bấm **Re-run failed jobs**. |
| Lỡ tạo PR vào `main` | Trong PR bấm **Edit** cạnh tiêu đề → đổi base sang `develop`. |
| PR validation đỏ vì tiêu đề | Bấm **Edit** tiêu đề, sửa theo dạng `feat(...)`/`chore: ...`. Check tự chạy lại. |
| Airflow không hiện task mới | Chờ 30 giây cho scheduler đọc lại DAG rồi tải lại trang. |
| `docker compose exec` báo container không chạy | Mở Docker Desktop, chờ đủ 5 container Up, rồi `docker compose up -d`. |
| Quay hỏng một cảnh | Quay lại riêng cảnh đó rồi ghép theo thứ tự cảnh, không cần quay lại từ đầu. |
