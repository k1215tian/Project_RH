from odoo import fields, models


class AccountAssetLog(models.Model):
    _name = 'account.asset.log'
    _description = 'Asset History Log'
    _order = 'log_date desc, id desc'
    _rec_name = 'name'

    name = fields.Char(string='Event', required=True, readonly=True)
    asset_id = fields.Many2one('account.asset.asset', string='Asset', required=True, ondelete='cascade')
    event_type = fields.Selection(
        [
            ('create', 'Create / Buy'),
            ('write', 'Update'),
            ('sold', 'Sold (Jual)'),
            ('disposal', 'Disposal (Dihancurkan)'),
        ],
        string='Event Type', required=True, readonly=True,
    )
    responsible_id = fields.Many2one(
        'hr.employee', string='Borrower', readonly=True, index=True,
        ondelete='set null',
    )
    details = fields.Text(string='Details', readonly=True)
    log_date = fields.Datetime(
        string='Date and Time', required=True, readonly=True,
        default=fields.Datetime.now, index=True,
    )
    user_id = fields.Many2one(
        'res.users', string='Changed By', required=True, readonly=True,
        default=lambda self: self.env.user,
    )
