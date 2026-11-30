# -*- coding: utf-8 -*-
"""Company VAS fields."""

from odoo import _, fields, models
from odoo.tools.float_utils import float_compare, float_is_zero

from .vas_demo_seed import (  # noqa: F401 — backward-compat re-exports for tests
    W10_DEMO_COMPANY_NAME,
    W10_DEMO_PARTNER_VAT,
    W11_BCTC_A28_ADVANCE,
    W11_BCTC_A28_CASH_DELTA,
    W11_BCTC_A28_CIP,
    W11_BCTC_A28_DEPOSIT,
    W11_BCTC_A28_EXP_6422,
    W11_BCTC_A28_INTANG,
    W11_BCTC_A28_INTANG_DEP,
    W11_BCTC_A28_PAY_INT,
    W11_BCTC_A28_PNL_DELTA,
    W11_BCTC_A28_RECV_INT,
    W11_BCTC_A28_REF,
    W11_BCTC_A28_REV_5111,
    W11_BCTC_A28_WARRANTY,
    W11_BCTC_BASE_ADMIN_6422,
    W11_BCTC_BASE_BS,
    W11_BCTC_BASE_CASH,
    W11_BCTC_BASE_PNL60,
    W11_BCTC_BASE_REV01,
    W11_BCTC_CF_EXTRA_CASH_OUT,
    W11_BCTC_CF_LABEL_REF,
    W11_BCTC_CIT_AMOUNT,
    W11_BCTC_COMPANY_NAME,
    W11_BCTC_EXPECT_ADMIN,
    W11_BCTC_EXPECT_BS,
    W11_BCTC_EXPECT_CASH,
    W11_BCTC_EXPECT_CASH_OPENING,
    W11_BCTC_EXPECT_DEP,
    W11_BCTC_EXPECT_PNL60,
    W11_BCTC_EXPECT_REV01,
    W11_BCTC_FINANCE_INCOME,
    W11_BCTC_FINANCE_REF,
    W11_BCTC_LOAN_INTEREST,
    W11_BCTC_NON_INTEREST_635,
    W11_BCTC_OPENING_CASH,
    W11_BCTC_OPENING_CASH_111,
    W11_BCTC_OPENING_CASH_112,
    W11_BCTC_OPENING_REF,
    W11_BCTC_OTHER_EXPENSE,
    W11_BCTC_OTHER_INCOME,
    W11_BCTC_PARTNER_VAT,
    W11_BCTC_PAY_CIT_REF,
    W11_BCTC_PAY_INTEREST_REF,
    W11_BCTC_SEED_REF,
)


class ResCompany(models.Model):
    _inherit = "res.company"

    vas_regime_id = fields.Many2one(
        "vas.regime",
        string="Chế độ kế toán VAS",
        help="Default VAS accounting regime for this company (TT133 / TT99).",
        ondelete="set null",
    )
    vas_start_date = fields.Date(
        string="Ngày bắt đầu ghi sổ VAS",
        help="Mốc cutoff: đồng bộ chỉ lấy chứng từ có ngày ≥ ngày này; "
        "post vas.move cũng chặn khi chưa khai hoặc ngày < mốc "
        "(trừ số dư đầu kỳ / đảo của nó). Nháp không bị chặn. "
        "Số dư đầu kỳ post đúng ngày này.",
    )
    vas_theo_doi_hang_di_duong = fields.Boolean(
        string="Theo dõi hàng đi đường (TK 151)",
        default=False,
        help="Bật: hóa đơn mua khi chưa nhập kho → Nợ 151 / Có 331; "
        "khi phiếu nhập IN (Vendor→Input) done → Nợ 156 / Có 151. "
        "Tắt (mặc định): 156 chỉ ghi lúc nhận hàng (R06).",
    )
    vas_boc_tach_khau_hao_htk = fields.Boolean(
        string="Bóc tách được số khấu hao nằm trong hàng tồn kho",
        default=False,
        help="TT133 cho doanh nghiệp tự xác định thuộc trường hợp nào; "
        "đây là chính sách kế toán của doanh nghiệp, phải thuyết minh "
        "trong B09. Mặc định: Không. Khi Có: nhập số KH nằm trong HTK "
        "cuối kỳ ở ô bên dưới (mã 03 và 11 dùng ở chặng sau).",
    )
    vas_khau_hao_trong_htk = fields.Float(
        string="Số khấu hao nằm trong HTK cuối kỳ",
        digits=(16, 2),
        default=0.0,
        help="Chỉ dùng khi bật «Bóc tách được số khấu hao nằm trong hàng tồn kho». "
        "Chặng B03-2 dùng số này cho mã 03 và mã 11.",
    )
    vas_has_exempt_sales = fields.Boolean(
        string="Có bán hàng không chịu thuế GTGT",
        default=False,
        help="Tắt (mặc định): mọi thuế đầu vào vào nhóm dùng riêng chịu thuế, "
        "ẩn cột mục đích trên màn phân loại. Bật: phân loại mục đích + "
        "phân bổ dùng chung theo tỷ lệ doanh thu.",
    )
    vas_pos_cash_account_id = fields.Many2one(
        "vas.account",
        string="TK quỹ nộp tiền quầy",
        ondelete="set null",
        help="Bên Nợ kết ca tiền mặt (Nợ 1111 / Có 131). "
        "Không dùng cho đối ứng rút/nộp giữa ca. "
        "Trống = 1111 (cờ TK mặc định, chặn khóa kỳ).",
    )
    vas_pos_io_pending_account_id = fields.Many2one(
        "vas.account",
        string="TK tạm rút/nộp két POS",
        ondelete="set null",
        help="Đối ứng nháp rút/nộp giữa ca (không ghi sổ tự động). "
        "Rút: Nợ TK này / Có quỹ. Nộp: Nợ quỹ / Có TK này. "
        "Kế toán đổi sang TK chi/nguồn đúng rồi Ghi sổ. "
        "Trống = 1388. Không dùng 131.",
    )
    vas_scrap_account_id = fields.Many2one(
        "vas.account",
        string="TK đối ứng hủy hàng",
        ondelete="set null",
        help="Bên Nợ phiếu hủy hàng (stock.scrap). Trống = 811 + cờ mặc định, "
        "chặn khóa kỳ. Không tự chọn 632/154/138.",
    )

    def _vas_gtgt_taxable_revenue_ratio(self, on_date):
        """Tỷ lệ DT chịu thuế / tổng DT bán ra trong kỳ chứa on_date.

        Luật 305.pdf Điều 14 khoản 1 điểm b (tr. 121).
        """
        self.ensure_one()
        on_date = fields.Date.to_date(on_date)
        period = self.env["vas.period"].search(
            [
                ("fiscalyear_id.company_id", "=", self.id),
                ("date_start", "<=", on_date),
                ("date_end", ">=", on_date),
            ],
            limit=1,
        )
        # Tổng DT bán ra: mọi có 511%; tử số chỉ DT chịu thuế (không gồm không chịu / miễn).
        domain_base = [
            ("move_id.company_id", "=", self.id),
            ("move_id.state", "=", "posted"),
            ("credit", ">", 0),
            ("account_id.code", "=like", "511%"),
        ]
        if period:
            domain_base.append(("period_id", "=", period.id))
        else:
            domain_base += [
                ("date", ">=", on_date.replace(day=1)),
                ("date", "<=", on_date),
            ]
        lines = self.env["vas.move.line"].search(domain_base)
        taxable = 0.0
        total = 0.0
        for line in lines:
            amt = line.credit
            total += amt
            tax = line.tax_id
            if not tax:
                continue
            tag = tax.declaration_value_tag or ""
            code = tax.code or ""
            if tag == "26" or code in ("GTGT_EXEMPT", "GTGT_NON_TAXABLE"):
                continue
            if tag in ("29", "30", "32", "32a") or code in (
                "GTGT_0",
                "GTGT_5",
                "GTGT_8",
                "GTGT_10",
            ) or tax.rate and float_compare(tax.rate, 0.0, 2) > 0:
                taxable += amt
        if float_is_zero(total, precision_digits=2):
            ratio = 1.0
        else:
            ratio = taxable / total
        return {
            "ratio": ratio,
            "numerator": taxable,
            "denominator": total,
            "period": period,
        }

    def vas_gtgt_declaration_block_reason(self, period=None):
        """Chặn lập tờ khai khi còn dòng CHƯA XÁC ĐỊNH (cấu hình bật)."""
        self.ensure_one()
        if not self.vas_has_exempt_sales:
            return False
        domain = [
            ("move_id.company_id", "=", self.id),
            ("move_id.state", "=", "posted"),
            ("tax_id", "!=", False),
            ("debit", ">", 0),
            ("account_id.code", "=like", "1331%"),
            ("use_purpose", "=", "unset"),
        ]
        if period:
            domain.append(("period_id", "=", period.id))
        count = self.env["vas.move.line"].search_count(domain)
        if count:
            return _(
                "Còn %(n)s dòng thuế đầu vào CHƯA XÁC ĐỊNH mục đích sử dụng — "
                "không được lập tờ khai GTGT.",
                n=count,
            )
        return False

