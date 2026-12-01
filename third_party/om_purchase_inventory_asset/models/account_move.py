from odoo import fields, models


class AccountMov(models.Model):
    _inherit = 'account.move'

    is_po_asset = fields.Boolean(string='Asset Purchase Order', default=False)

    def _post(self, soft=True):
        posted_moves = super()._post(soft=soft)

        posted_asset_moves = posted_moves.filtered(
            lambda move: move.move_type == 'in_invoice' and move.state == 'posted'
        )
        purchase_lines = posted_asset_moves.invoice_line_ids.filtered(
            lambda line: line.purchase_line_id.order_id.is_po_asset
        ).mapped('purchase_line_id')
        asset_bill_lines = purchase_lines.mapped('invoice_lines').filtered(
            lambda line: line.move_id.state == 'posted' and line.move_id.move_type == 'in_invoice'
        ).sorted('id')
        for line in asset_bill_lines:
            line.asset_create()

        return posted_moves
