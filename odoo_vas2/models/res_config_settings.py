# -*- coding: utf-8 -*-
from odoo import Command, _, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    vas_regime_id = fields.Many2one(
        related='company_id.vas_regime_id',
        readonly=False,
        string='Chế độ kế toán VAS',
    )
    vas_start_date = fields.Date(
        related='company_id.vas_start_date',
        readonly=False,
        string='Ngày bắt đầu ghi sổ VAS',
    )
    vas_theo_doi_hang_di_duong = fields.Boolean(
        related='company_id.vas_theo_doi_hang_di_duong',
        readonly=False,
        string='Theo dõi hàng đi đường (TK 151)',
    )
    vas_boc_tach_khau_hao_htk = fields.Boolean(
        related='company_id.vas_boc_tach_khau_hao_htk',
        readonly=False,
        string='Bóc tách được số khấu hao nằm trong hàng tồn kho',
    )
    vas_khau_hao_trong_htk = fields.Float(
        related='company_id.vas_khau_hao_trong_htk',
        readonly=False,
        string='Số khấu hao nằm trong HTK cuối kỳ',
        digits=(16, 2),
    )
    vas_has_exempt_sales = fields.Boolean(
        related='company_id.vas_has_exempt_sales',
        readonly=False,
        string='Có bán hàng không chịu thuế GTGT',
    )
    vas_pos_cash_account_id = fields.Many2one(
        related='company_id.vas_pos_cash_account_id',
        readonly=False,
        string='TK quỹ nộp tiền quầy',
    )
    vas_pos_io_pending_account_id = fields.Many2one(
        related='company_id.vas_pos_io_pending_account_id',
        readonly=False,
        string='TK tạm rút/nộp két POS',
    )
    vas_scrap_account_id = fields.Many2one(
        related='company_id.vas_scrap_account_id',
        readonly=False,
        string='TK đối ứng hủy hàng',
    )

    def action_vas_load_sample(self):
        """Nạp hai công ty thử sẵn có trong module. Idempotent, không đụng công ty đang dùng."""
        self.ensure_one()
        Company = self.env["res.company"]
        Company._vas_w10_ensure_click_demo()
        Company._vas_w11_ensure_bctc_demo()
        sample = Company.search([("name", "=", "W11-Thử BCTC")], limit=1)
        closing = Company.search([("name", "=", "W10-Thử Kết Chuyển")], limit=1)
        links = [
            Command.link(company.id)
            for company in (sample | closing)
            if company and company not in self.env.user.company_ids
        ]
        if links:
            self.env.user.write({"company_ids": links})
        if sample:
            self.env.user.company_id = sample
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Dữ liệu mẫu VAS"),
                "message": _(
                    "Đã nạp W11-Thử BCTC (sổ và báo cáo 2026) và "
                    "W10-Thử Kết Chuyển (kết chuyển tháng 6 và tháng 12). "
                    "Đang chuyển sang W11."
                ),
                "type": "success",
                "sticky": True,
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }

    def action_vas_sync_now(self):
        self.ensure_one()
        stats = self.env['vas.sync'].sync_company(self.company_id)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Đồng bộ VAS'),
                'message': str(stats),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.client', 'tag': 'soft_reload'},
            },
        }
