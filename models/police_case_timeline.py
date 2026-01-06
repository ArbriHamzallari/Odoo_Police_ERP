# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class PoliceCaseTimeline(models.Model):
    _name = 'police.case.timeline'
    _description = 'Case Timeline Entry'
    _order = 'timestamp desc'

    case_id = fields.Many2one('police.case', string='Case', required=True, ondelete='cascade', index=True)
    action_type = fields.Char(string='Action Type', required=True)
    description = fields.Text(string='Description', required=True)
    officer_id = fields.Many2one('hr.employee', string='Officer', ondelete='set null')
    timestamp = fields.Datetime(string='Timestamp', default=fields.Datetime.now, required=True)

