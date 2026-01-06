# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class PoliceRoster(models.Model):
    _name = 'police.roster'
    _description = 'Roster (Week-based plan)'

    name = fields.Char(string='Roster Name', required=True)
    hq_id = fields.Many2one('police.hq', string='HQ', ondelete='cascade')
    police_category_id = fields.Many2one('police.category', string='Category', ondelete='cascade')
    week_start = fields.Date(string='Week Start', required=True)
    week_end = fields.Date(string='Week End', required=True)
    line_ids = fields.One2many('police.roster.line', 'roster_id', string='Roster Lines')
    active = fields.Boolean(string='Active', default=True)

