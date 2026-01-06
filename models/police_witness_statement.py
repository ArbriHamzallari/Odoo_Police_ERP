# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class PoliceWitnessStatement(models.Model):
    _name = 'police.witness.statement'
    _description = 'Witness Statement'

    name = fields.Char(string='Statement Reference', required=True, copy=False, readonly=True, index=True, default='New')
    case_id = fields.Many2one('police.case', string='Case', required=True, ondelete='cascade')
    person_id = fields.Many2one('police.person', string='Witness', ondelete='set null', 
                                domain="[('person_type', '=', 'witness'), ('id', 'in', case_witness_ids)]")
    witness_name = fields.Char(string='Witness Name')
    witness_contact = fields.Char(string='Contact (Phone/Email)')
    statement_text = fields.Text(string='Statement', required=True)
    taken_by_id = fields.Many2one('hr.employee', string='Taken By', domain=[('is_officer', '=', True)], ondelete='set null')
    taken_at = fields.Datetime(string='Taken At', default=fields.Datetime.now, required=True)
    
    # Computed field for domain
    case_witness_ids = fields.Many2many('police.person', compute='_compute_case_witnesses', store=False)
    
    @api.depends('case_id', 'case_id.person_ids')
    def _compute_case_witnesses(self):
        """Compute list of witnesses from case for domain filtering"""
        for record in self:
            if record.case_id:
                witnesses = record.case_id.person_ids.filtered(lambda p: p.person_type == 'witness')
                record.case_witness_ids = witnesses.ids
            else:
                record.case_witness_ids = []
    
    @api.onchange('case_id')
    def _onchange_case_id(self):
        """Auto-fill witness information when case is selected"""
        if self.case_id:
            # Get witnesses from case
            witnesses = self.case_id.person_ids.filtered(lambda p: p.person_type == 'witness')
            
            # Auto-fill taken_by with current employee (if available)
            current_employee = self.env['hr.employee'].search([
                ('user_id', '=', self.env.user.id),
                ('is_officer', '=', True),
            ], limit=1)
            if current_employee:
                self.taken_by_id = current_employee
            
            # If only one witness → auto-select
            if len(witnesses) == 1:
                witness = witnesses[0]
                self.person_id = witness
                self.witness_name = witness.name
                self.witness_contact = witness.phone or witness.email or ''
            # If multiple → clear fields to allow selection
            elif len(witnesses) > 1:
                self.person_id = False
                self.witness_name = ''
                self.witness_contact = ''
            # If no witnesses → clear fields
            else:
                self.person_id = False
                self.witness_name = ''
                self.witness_contact = ''
        else:
            self.person_id = False
            self.witness_name = ''
            self.witness_contact = ''
            self.taken_by_id = False
    
    @api.onchange('person_id')
    def _onchange_person_id(self):
        """Auto-fill witness name and contact when person is selected"""
        if self.person_id:
            self.witness_name = self.person_id.name
            self.witness_contact = self.person_id.phone or self.person_id.email or ''
    
    @api.model
    def create(self, vals):
        """Override create to auto-fill fields if not provided"""
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('police.witness.statement') or 'New'
        
        # Auto-fill taken_by if not provided
        if not vals.get('taken_by_id'):
            current_employee = self.env['hr.employee'].search([
                ('user_id', '=', self.env.user.id),
                ('is_officer', '=', True),
            ], limit=1)
            if current_employee:
                vals['taken_by_id'] = current_employee.id
        
        # Auto-fill from case if case_id provided
        if vals.get('case_id') and not vals.get('person_id'):
            case = self.env['police.case'].browse(vals['case_id'])
            witnesses = case.person_ids.filtered(lambda p: p.person_type == 'witness')
            if len(witnesses) == 1:
                witness = witnesses[0]
                vals['person_id'] = witness.id
                if not vals.get('witness_name'):
                    vals['witness_name'] = witness.name
                if not vals.get('witness_contact'):
                    vals['witness_contact'] = witness.phone or witness.email or ''
        
        # Auto-fill from person if person_id provided
        if vals.get('person_id') and not vals.get('witness_name'):
            person = self.env['police.person'].browse(vals['person_id'])
            if not vals.get('witness_name'):
                vals['witness_name'] = person.name
            if not vals.get('witness_contact'):
                vals['witness_contact'] = person.phone or person.email or ''
        
        return super(PoliceWitnessStatement, self).create(vals)

