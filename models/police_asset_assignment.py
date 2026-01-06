# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceAssetAssignment(models.Model):
    _name = 'police.asset.assignment'
    _description = 'Asset Assignment'

    asset_id = fields.Many2one('police.asset', string='Asset', required=True, ondelete='cascade')
    officer_id = fields.Many2one('hr.employee', string='Officer', required=True, domain=[('is_officer', '=', True)], ondelete='restrict')
    date_from = fields.Date(string='From Date', required=True, default=fields.Date.today)
    date_to = fields.Date(string='To Date')

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for record in self:
            if record.date_to and record.date_to < record.date_from:
                raise ValidationError(_('End date must be greater than or equal to start date!'))


