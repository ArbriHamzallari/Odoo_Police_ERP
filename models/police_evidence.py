# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceEvidence(models.Model):
    _name = 'police.evidence'
    _description = 'Evidence'

    name = fields.Char(string='Evidence Name', required=True)
    case_id = fields.Many2one('police.case', string='Case', required=True, ondelete='cascade')
    evidence_type = fields.Selection([
        ('weapon', 'Weapon'),
        ('document', 'Document'),
        ('fingerprint', 'Fingerprint'),
        ('dna', 'DNA Sample'),
        ('photo', 'Photo'),
        ('video', 'Video'),
        ('other', 'Other'),
    ], string='Evidence Type', default='other')
    description = fields.Text(string='Description')
    collected_at = fields.Datetime(string='Collected At', default=fields.Datetime.now)
    collected_by_id = fields.Many2one('hr.employee', string='Collected By', domain=[('is_officer', '=', True)], ondelete='set null')
    attachment_ids = fields.Many2many('ir.attachment', 'police_evidence_attachment_rel', 'evidence_id', 'attachment_id', string='Attachments')
    chain_of_custody_status = fields.Selection([
        ('collected', 'Collected'),
        ('logged', 'Logged'),
        ('stored', 'Stored'),
        ('analyzed', 'Analyzed'),
        ('returned', 'Returned'),
        ('destroyed', 'Destroyed'),
    ], string='Chain of Custody Status', default='collected')


