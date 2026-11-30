# Kế hoạch fix module `odoo_vas2`

- Phiên bản module: `19.0.1.102.0` — commit `7df1b42` (nhánh `connecta_vas`)
- Nguồn: review tĩnh theo skill `odoo-19-review`, `ruff 0.17.2` (venv project), đọc trực tiếp source.
- Chưa chạy test Odoo (655 test method trong `tests/`) — mọi mục cần xác nhận lại bằng test sau khi fix.

Trạng thái: `[ ]` chưa làm · `[~]` đang làm · `[x]` xong

---

## P1 — Lỗi xác nhận, fix ngay

### [x] VAS-01 · Migration 19.0.1.90.0 lỗi `NameError` khi upgrade
- File: `migrations/19.0.1.90.0/post-migrate.py` (dòng 31 và 76)
- Hiện trạng: hàm `migrate` định nghĩa 2 lần; bản thứ hai (dòng 76) ghi đè bản đầu và dùng `display_name` chưa định nghĩa (ruff `F811`, `F821`).
- Ảnh hưởng: DB đang ở version < 1.90 không upgrade được lên bản hiện tại.
- Fix: gộp thành một hàm `migrate`, giữ `display_name = _names()` ở đầu, rồi tới phần cập nhật exclusion và dọn menu cũ.
- Kiểm tra: `ruff check migrations/19.0.1.90.0 --select F811,F821`; upgrade thử một DB bản 1.89.

### [x] VAS-02 · `cron_sync_all` không cô lập lỗi giữa các công ty
- File: `models/vas_sync.py:132-138`
- Hiện trạng: `try/except Exception` không có savepoint. Lỗi SQL ở một công ty làm transaction bị abort, các công ty sau đều fail, dữ liệu ghi dở của công ty lỗi có thể bị commit.
- Fix:
  ```python
  for company in companies:
      try:
          with self.env.cr.savepoint():
              self.sync_company(company)
      except Exception:
          _logger.exception('VAS sync failed for company %s', company.display_name)
  ```
- Kiểm tra: test có 2 công ty, công ty đầu ném lỗi DB, công ty sau vẫn đồng bộ được.

---

## P2 — Rủi ro vận hành / phân quyền, fix trước khi lên production

### [x] VAS-03 · Phân quyền chỉ dành cho admin
- File: `security/ir.model.access.csv` (104/114 dòng dùng `base.group_system`)
- Ảnh hưởng: kế toán thường không dùng được module, dễ phải cấp quyền Settings cho user nghiệp vụ.
- Fix:
  - Tạo nhóm `group_vas_user` (kế toán VAS, implied `account.group_account_user`) và `group_vas_manager` (implied `group_vas_user`).
  - User: đọc/ghi chứng từ, báo cáo; Manager: cấu hình (regime, rule, account map, closing rule), xóa, khóa kỳ.
  - Giữ `base.group_system` chỉ cho các model thuần cấu hình hệ thống.
  - Kiểm tra lại `groups=` trên menu/action trong `views/`.
- Kiểm tra: test với user chỉ có `group_vas_user` (đọc OK, sửa cấu hình bị `AccessError`).

### [x] VAS-04 · Dữ liệu demo nạp như data thật
- File: `__manifest__.py` (`data/vas_w10_click_demo.xml`, `data/vas_w11_bctc_demo.xml`), `models/res_company.py:242` (`_vas_w10_ensure_click_demo`, `_vas_w11_ensure_bctc_demo`)
- Hiện trạng: mỗi lần cài tạo công ty demo + số dư mẫu, bật USD. File W10 không có `noupdate`, chạy lại mỗi lần upgrade.
- Fix: chuyển 2 file sang khóa `demo` trong manifest (hoặc thành nút/wizard thủ công); tách các hàm `_vas_w1x_ensure_*_demo` ra file riêng (vd. `models/vas_demo_seed.py`).
- Lưu ý: DB đã cài cần dọn công ty demo thủ công hoặc bằng migration có kiểm tra marker `W10-DEMO-SEED`.

---

## P3 — Cấu trúc & hiệu năng

### [ ] VAS-05 · Tách `vas_sync.py` (4772 dòng)
- Tách theo nhóm sự kiện: bán hàng, mua hàng, kho, chi phí, lương, hủy/đảo bút toán — theo mẫu `vas_sync_pos.py`.
- Cũng xem xét: `vas_report_snapshot.py` (3943), `res_company.py` (1711), `vas_costing_period.py` (1617).
- Trước mỗi lần tách: chạy GitNexus `impact` cho hàm/model bị di chuyển (index cần `analyze` lại sau mỗi commit lớn).

### [x] VAS-06 · Gán lại `self` để truyền context gom cảnh báo
- File: `models/vas_sync.py:166`, `models/vas_sync.py:4009` (ruff `PLW0642`)
- Fix: dùng biến riêng (`sync = self.with_context(...)`) hoặc object/dict kết quả truyền tường minh, thay vì list mutable trong context.

### [ ] VAS-07 · Truy vấn trong vòng lặp (N+1)
- Heuristic tìm được ~43 chỗ `search`/`browse` ngay trong vòng `for` ở `models/`.
- Ưu tiên luồng đồng bộ (`vas_sync*.py`) và giá thành (`vas_costing_*.py`, `vas_allocation_run.py`).
- Fix: search một lần ngoài vòng lặp + map theo key, hoặc `_read_group`.
- Lệnh liệt kê lại:
  `rg -n -B3 '\.(search|search_count|browse)\(' --type py -g '!tests/**' models | rg -A3 '^\S+-\s+for '`

### [ ] VAS-08 · Gom migration
- 48 thư mục trong `migrations/`. Sau khi mọi môi trường đã lên ≥ bản hiện tại, xóa migration cũ không còn cần.

---

## P4 — Dọn dẹp & công cụ

### [x] VAS-09 · Xóa file debug đang được track trong git
- `_measure_b03_10_11.py`, `_probe_b09_manual_warn.py`, `_gap_names_utf8.txt`, `_pdf_15581_b03.txt`, `_pdf_15581_b09.txt`, `_pdf_15583_b03.txt`, `_pdf_15583_b09.txt`, `_w11_b03_suite4.exit.txt`, `_w11_b03_suite5.exit.txt`, `_w11_b03_suite6.exit.txt`
- Thêm vào `.gitignore`: `/_*.py` (trừ `__init__.py`, `__manifest__.py`), `/_*.txt`, `__pycache__/`.

### [~] VAS-10 · Cấu hình ruff cho Odoo + sửa tự động
- Hiện tại (rule mặc định): 1129 lỗi, 490 sửa được bằng `--fix`.
- Tạo `ruff.toml`, ví dụ:
  ```toml
  target-version = "py312"
  line-length = 120
  exclude = ["migrations/*/__pycache__"]

  [lint]
  select = ["E", "F", "W", "B", "I", "UP", "SIM", "PERF"]
  ignore = [
      "UP009",  # coding header — giữ theo style Odoo
      "UP031",  # % formatting — Odoo dùng cho _() và logger
      "UP032",
      "RUF012", # _sql_constraints / selection class attrs
  ]

  [lint.per-file-ignores]
  "__manifest__.py" = ["B018"]
  "__init__.py" = ["F401"]
  "tests/**" = ["F841"]

  [lint.isort]
  known-first-party = ["odoo_vas2"]
  known-third-party = ["odoo"]
  section-order = ["future", "standard-library", "third-party", "first-party", "local-folder"]
  ```
- Thứ tự: `ruff check . --fix` (chỉ safe fix) → review diff → chạy test → commit riêng.
- Còn lại cần xử lý tay: 221 `F401` (import thừa ngoài `__init__.py`), 16 `F841`, 15 `RUF059`.
- Thêm pre-commit hook chạy ruff.

---

## Đã kiểm tra — không cần fix
- `B023` (loop variable trong lambda) ở `vas_allocation_run.py`, `vas_asset.py`, `vas_costing_immediate.py`, `vas_gtgt_declaration.py`, `vas_sync.py`, `vas_tax_deduction_check.py`, `vas_variance_*.py`: lambda dùng ngay trong `filtered()` → báo nhầm.
- SQL f-string `models/vas_account_map_review.py:39`: chỉ chèn `self._table` → không có SQL injection.
- `migrations/19.0.1.7.0/post-migrate.py:123` `ALTER TABLE` f-string: tên bảng/cột lấy từ hằng trong code.
- Không có controller HTTP, không có `cr.commit()`, `sudo()` dùng ít.
- 58 record rule đa công ty có sẵn; các model thiếu ACL đều là `AbstractModel`.

## Chưa kiểm tra (cần làm thêm)
- Chạy toàn bộ test: `odoo-bin -d <db_test> -i odoo_vas2 --test-tags /odoo_vas2 --stop-after-init`
- Review sâu nghiệp vụ (bút toán đồng bộ, khóa kỳ, tờ khai GTGT, BCTC B01a/B02/B03/B09).
- Review JS/OWL trong `static/src/`.
- Truy vết phụ thuộc bằng GitNexus `context`/`impact` cho từng mục P3.
