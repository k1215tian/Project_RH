from odoo import fields, models, tools


class AssetAssetReport(models.Model):
    _inherit = 'asset.asset.report'

    purchase_product_category_id = fields.Many2one(
        'product.category', string='Purchase Product Category', readonly=True,
    )
    responsible_id = fields.Many2one('hr.employee', string='Borrower', readonly=True)

    def init(self):
        super().init()
        tools.drop_view_if_exists(self._cr, 'asset_asset_report')
        self._cr.execute("""
            CREATE VIEW asset_asset_report AS (
                SELECT
                    MIN(dl.id) AS id,
                    dl.name AS name,
                    dl.depreciation_date AS depreciation_date,
                    a.date AS date,
                    CASE WHEN dlmin.id = MIN(dl.id) THEN a.value ELSE 0 END AS gross_value,
                    dl.amount AS depreciation_value,
                    dl.amount AS installment_value,
                    CASE WHEN m.state = 'posted' THEN dl.amount ELSE 0 END AS posted_value,
                    CASE WHEN m.state IS NULL OR m.state = 'draft' THEN dl.amount ELSE 0 END AS unposted_value,
                    dl.asset_id AS asset_id,
                    (m.state = 'posted') AS move_check,
                    a.category_id AS asset_category_id,
                    a.partner_id AS partner_id,
                    a.state AS state,
                    COUNT(dl.*) AS installment_nbr,
                    COUNT(dl.*) AS depreciation_nbr,
                    a.company_id AS company_id,
                    a.purchase_product_category_id AS purchase_product_category_id,
                    a.responsible_id AS responsible_id
                FROM account_asset_depreciation_line dl
                LEFT JOIN account_asset_asset a ON a.id = dl.asset_id
                LEFT JOIN account_move m ON m.id = dl.move_id
                LEFT JOIN (
                    SELECT MIN(d.id) AS id, ac.id AS ac_id
                    FROM account_asset_depreciation_line d
                    INNER JOIN account_asset_asset ac ON ac.id = d.asset_id
                    GROUP BY ac.id
                ) dlmin ON dlmin.ac_id = a.id
                WHERE a.active IS TRUE AND (m.state IS NULL OR m.state != 'cancel')
                GROUP BY
                    dl.amount, dl.asset_id, dl.depreciation_date, dl.name,
                    a.date, m.state, a.state, a.category_id, a.partner_id,
                    a.company_id, a.value, a.id, a.salvage_value, dlmin.id,
                    a.purchase_product_category_id, a.responsible_id
            )
        """)
