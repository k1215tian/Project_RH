from math import floor

from odoo import Command, fields, models, _
from odoo.exceptions import UserError
from odoo.tools import float_compare


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    def _get_received_purchase_move_lines(self, purchase_line):
        self.ensure_one()
        moves = purchase_line.move_ids.filtered(
            lambda move: move.state == 'done'
            and move.location_id.usage in ('supplier', 'transit')
            and move.location_dest_id.usage == 'internal'
        )
        return moves.move_line_ids.filtered(lambda line: line.quantity > 0)

    def _asset_quantity_in_product_uom(self, quantity, uom):
        return uom._compute_quantity(quantity, self.product_id.uom_id)

    def asset_create(self):
        self.ensure_one()
        purchase_line = self.purchase_line_id
        order = purchase_line.order_id
        if order.is_po_asset and self.move_id.move_type == 'in_invoice' and not self.asset_category_id:
            raise UserError(_(
                'Set an asset category on the product or vendor bill line for "%s".',
                self.product_id.display_name,
            ))
        if not (
            self.asset_category_id
            and self.move_id.move_type == 'in_invoice'
            and order.is_po_asset
            and purchase_line
        ):
            return super().asset_create()
        if self.asset_category_id.type != 'purchase':
            raise UserError(_('Asset category "%s" must be a purchase category.', self.asset_category_id.display_name))

        received_lines = self._get_received_purchase_move_lines(purchase_line)
        received_qty = sum(
            self._asset_quantity_in_product_uom(line.quantity, line.product_uom_id)
            for line in received_lines
        )
        posted_bill_lines = purchase_line.invoice_lines.filtered(
            lambda line: line.move_id.state == 'posted' and line.move_id.move_type == 'in_invoice'
        )
        received_units = floor(received_qty + 1e-6)
        prior_billed_qty = sum(
            self._asset_quantity_in_product_uom(line.quantity, line.product_uom_id)
            for line in posted_bill_lines.sorted('id')
            if line.id < self.id
        )
        current_line_qty = self._asset_quantity_in_product_uom(self.quantity, self.product_uom_id)
        line_target_qty = min(floor(current_line_qty + 1e-6), max(received_units - floor(prior_billed_qty + 1e-6), 0))
        assets_for_bill_line = self.env['account.asset.asset'].sudo().search_count([
            ('original_move_line_ids', 'in', self.id),
        ])
        remaining = max(line_target_qty - assets_for_bill_line, 0)
        if not remaining:
            return True

        # Value each asset using the current bill line's unit cost in company currency.
        invoiced_line_qty = self._asset_quantity_in_product_uom(self.quantity, self.product_uom_id)
        if float_compare(invoiced_line_qty, 0, precision_digits=6) <= 0:
            return True
        capitalized_value = abs(self.balance + self._get_asset_capitalized_tax())
        unit_value = self.company_currency_id.round(capitalized_value / invoiced_line_qty)
        category = self.asset_category_id
        assets = self.env['account.asset.asset']

        for receipt_line in received_lines:
            receipt_qty = floor(
                self._asset_quantity_in_product_uom(receipt_line.quantity, receipt_line.product_uom_id) + 1e-6
            )
            already_linked = self.env['account.asset.asset'].sudo().search_count([
                ('stock_move_line_id', '=', receipt_line.id),
            ])
            for _index in range(max(receipt_qty - already_linked, 0)):
                if not remaining:
                    break
                sequence = self.env['ir.sequence'].sudo().next_by_code('purchase.received.asset')
                vals = {
                    'name': receipt_line.product_id.display_name,
                    'code': sequence or '/',
                    'category_id': category.id,
                    'value': unit_value,
                    'partner_id': self.move_id.partner_id.id,
                    'company_id': self.company_id.id,
                    'currency_id': self.company_currency_id.id,
                    'date': self.move_id.invoice_date or self.move_id.date or fields.Date.context_today(self),
                    'invoice_id': self.move_id.id,
                    'original_move_line_ids': [Command.set(self.ids)],
                    'purchase_order_id': order.id,
                    'purchase_line_id': purchase_line.id,
                    'stock_picking_id': receipt_line.picking_id.id,
                    'stock_move_line_id': receipt_line.id,
                    'lot_id': receipt_line.lot_id.id,
                    'location_id': receipt_line.location_dest_id.id,
                }
                vals.update(self.env['account.asset.asset'].onchange_category_id_values(category.id)['value'])
                vals['salvage_value'] = category._get_salvage_value(unit_value)
                asset = self.env['account.asset.asset'].create(vals)
                assets |= asset
                remaining -= 1

        if category.open_asset:
            for asset in assets:
                if asset.date_first_depreciation == 'manual':
                    asset.first_depreciation_manual_date = asset.date
            assets.validate()
        return True
