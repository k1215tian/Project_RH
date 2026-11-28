from odoo import fields, models


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    asset_ids = fields.One2many('account.asset.asset', 'stock_move_line_id', string='Assets', readonly=True)
