# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceCase(models.Model):
    _name = 'police.case'
    _description = 'Police Case'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Case Number', required=True, copy=False, readonly=True, index=True, default='New')
    title = fields.Char(string='Case Title', required=True)
    incident_id = fields.Many2one('police.incident.report', string='Related Incident', ondelete='set null', readonly=True)
    category_id = fields.Many2one('police.incident.category', string='Category', ondelete='set null')
    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ], string='Priority', default='medium', tracking=True)
    state = fields.Selection([
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('closed', 'Closed'),
    ], string='State', default='open', tracking=True)
    opened_at = fields.Datetime(string='Opened At', default=fields.Datetime.now)
    closed_at = fields.Datetime(string='Closed At', readonly=True)
    location_id = fields.Many2one('police.location', string='Location', ondelete='restrict')
    district_id = fields.Many2one('police.district', string='District', related='location_id.district_id', store=True, readonly=True)
    hq_id = fields.Many2one('police.hq', string='HQ', related='incident_id.hq_id', store=True, readonly=True)
    
    lead_officer_id = fields.Many2one('hr.employee', string='Case Leader', domain=[('is_officer', '=', True)], ondelete='set null')
    assigned_officer_ids = fields.Many2many('hr.employee', 'police_case_officer_rel', 'case_id', 'officer_id', string='Assigned Officers', domain=[('is_officer', '=', True)])
    
    task_ids = fields.One2many('police.case.task', 'case_id', string='Tasks')
    evidence_ids = fields.One2many('police.evidence', 'case_id', string='Evidence')
    person_ids = fields.Many2many('police.person', 'police_case_person_rel', 'case_id', 'person_id', string='People')
    dispatch_assignment_ids = fields.One2many('police.dispatch.assignment', 'case_id', string='Dispatch Assignments')
    witness_statement_ids = fields.One2many('police.witness.statement', 'case_id', string='Witness Statements')
    medical_request_ids = fields.One2many('police.medical.request', 'case_id', string='Medical Requests')
    forensics_request_ids = fields.One2many('police.forensics.request', 'case_id', string='Forensics Requests')
    timeline_ids = fields.One2many('police.case.timeline', 'case_id', string='Timeline')
    
    # Auto-close conditions
    no_evidence_flag = fields.Boolean(string='No Evidence', default=False, help='Mark if no evidence to collect')
    no_witnesses_flag = fields.Boolean(string='No Witnesses', default=False, help='Mark if no witnesses available')
    final_report_summary = fields.Text(string='Final Report Summary')
    leader_approval = fields.Boolean(string='Leader Approval', default=False)
    
    workload_score = fields.Float(string='Workload Score', compute='_compute_workload_score', store=False)
    
    can_close = fields.Boolean(string='Can Close', compute='_compute_can_close', store=False)

    @api.depends('task_ids', 'priority')
    def _compute_workload_score(self):
        for record in self:
            priority_weights = {'low': 1, 'medium': 2, 'high': 3, 'urgent': 5}
            base_score = priority_weights.get(record.priority, 1)
            task_count = len(record.task_ids.filtered(lambda t: t.state != 'done'))
            record.workload_score = base_score * (1 + task_count * 0.1)
    
    @api.depends('evidence_ids', 'no_evidence_flag', 'witness_statement_ids', 'no_witnesses_flag', 'final_report_summary', 'leader_approval')
    def _compute_can_close(self):
        for record in self:
            has_evidence = len(record.evidence_ids) > 0 or record.no_evidence_flag
            has_witnesses = len(record.witness_statement_ids) > 0 or record.no_witnesses_flag
            has_report = bool(record.final_report_summary)
            approved = record.leader_approval
            
            record.can_close = has_evidence and has_witnesses and has_report and approved

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('police.case') or 'New'
        result = super(PoliceCase, self).create(vals)
        # Auto-assign leader if not set
        if not result.lead_officer_id:
            result._auto_assign_leader()
        # Auto-create people and evidence from incident
        result._auto_create_people_from_incident()
        result._auto_create_evidence_from_incident()
        return result
    
    def _auto_assign_leader(self):
        """Auto-assign case leader: sergeant of primary category or most senior dispatched officer"""
        if not self.incident_id or not self.incident_id.hq_id:
            return
        
        # Get primary responding category from dispatch assignments
        assignments = self.dispatch_assignment_ids
        if not assignments:
            return
        
        # Group by category
        categories = assignments.mapped('officer_id.police_category_id')
        if not categories:
            return
        
        primary_category = categories[0]  # Simplified: use first category
        
        # Try to get sergeant for that category
        sergeant = False
        if primary_category.category_type == 'traffic':
            sergeant = self.incident_id.hq_id.sergeant_traffic_id
        elif primary_category.category_type == 'public_order':
            sergeant = self.incident_id.hq_id.sergeant_public_order_id
        elif primary_category.category_type == 'eagles':
            sergeant = self.incident_id.hq_id.sergeant_eagles_id
        
        if sergeant:
            self.lead_officer_id = sergeant
        else:
            # Fallback: most senior officer (by rank level)
            officers = assignments.mapped('officer_id').filtered(lambda o: o.rank_id)
            if officers:
                senior_officer = max(officers, key=lambda o: o.rank_id.level if o.rank_id else 0)
                self.lead_officer_id = senior_officer
    
    def write(self, vals):
        result = super(PoliceCase, self).write(vals)
        
        # Auto-transition to in_progress when first officer arrives
        if 'dispatch_assignment_ids' in vals or any(field in vals for field in ['state']):
            for record in self:
                if record.state == 'open':
                    # Check if any dispatch assignment has arrived
                    if record.dispatch_assignment_ids.filtered(lambda a: a.arrival_time):
                        record.write({'state': 'in_progress'})
                        record._log_timeline('state_change', 'Case moved to In Progress - first officer arrived')
        
        # Auto-update forensics and medical request states when case state changes
        if 'state' in vals:
            for record in self:
                # Update forensics requests: case active → in_progress
                if vals['state'] == 'in_progress':
                    for forensics_req in record.forensics_request_ids.filtered(lambda r: r.state == 'assigned'):
                        forensics_req.state = 'in_progress'
                    for medical_req in record.medical_request_ids.filtered(lambda r: r.state == 'assigned'):
                        medical_req.state = 'in_progress'
                # Update requests: case closed → completed
                elif vals['state'] == 'closed':
                    for forensics_req in record.forensics_request_ids.filtered(lambda r: r.state not in ['completed', 'cancelled']):
                        forensics_req.state = 'completed'
                    for medical_req in record.medical_request_ids.filtered(lambda r: r.state not in ['completed', 'cancelled']):
                        medical_req.state = 'completed'
        
        return result
    
    def action_close(self):
        """Close case if conditions are met"""
        for record in self:
            if not record.can_close:
                raise ValidationError(_('Cannot close case. Please ensure:\n- Evidence collected or "No Evidence" flagged\n- Witness statements taken or "No Witnesses" flagged\n- Final report summary filled\n- Leader approval given'))
            
            record.write({
                'state': 'closed',
                'closed_at': fields.Datetime.now(),
            })
            record._log_timeline('closed', 'Case closed')
    
    def action_view_incident(self):
        """Open related incident report"""
        self.ensure_one()
        if not self.incident_id:
            return False
        return {
            'type': 'ir.actions.act_window',
            'name': 'Incident Report',
            'res_model': 'police.incident.report',
            'res_id': self.incident_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
    
    def _log_timeline(self, action_type, description, officer=None):
        """Log timeline entry"""
        self.env['police.case.timeline'].create({
            'case_id': self.id,
            'action_type': action_type,
            'description': description,
            'officer_id': officer.id if officer else False,
            'timestamp': fields.Datetime.now(),
        })
    
    def _auto_create_people_from_incident(self):
        """Auto-create people (victims, witnesses, suspects) from incident report"""
        if not self.incident_id:
            return
        
        incident = self.incident_id
        
        # Create person from reporter information
        if incident.reporter_name:
            # Determine person type from reporter_type
            person_type_map = {
                'victim': 'victim',
                'witness': 'witness',
                'anonymous': 'witness',  # Anonymous reporters are treated as witnesses
            }
            person_type = person_type_map.get(incident.reporter_type, 'witness')
            
            # Check for duplicates using National ID or phone number
            existing_person = False
            if incident.reporter_phone:
                existing_person = self.env['police.person'].search([
                    ('phone', '=', incident.reporter_phone),
                ], limit=1)
            
            # If no duplicate found, create person
            if not existing_person:
                person_vals = {
                    'name': incident.reporter_name,
                    'phone': incident.reporter_phone or '',
                    'email': incident.reporter_email or '',
                    'person_type': person_type,
                }
                person = self.env['police.person'].create(person_vals)
                # Link person to case
                self.person_ids = [(4, person.id)]
            else:
                # Link existing person to case if not already linked
                if existing_person not in self.person_ids:
                    self.person_ids = [(4, existing_person.id)]
    
    def _auto_create_evidence_from_incident(self):
        """Auto-create evidence record from incident"""
        if not self.incident_id:
            return
        
        # Check if evidence already exists for this case
        existing_evidence = self.env['police.evidence'].search([
            ('case_id', '=', self.id),
        ], limit=1)
        
        if existing_evidence:
            return
        
        # Get current employee (officer creating the case) for collected_by
        current_employee = self.env['hr.employee'].search([
            ('user_id', '=', self.env.user.id),
            ('is_officer', '=', True),
        ], limit=1)
        
        # Create evidence record
        evidence_vals = {
            'case_id': self.id,
            'name': f'Initial Evidence - {self.name}',
            'evidence_type': 'other',  # Default type, can be changed later
            'collected_at': fields.Datetime.now(),
            'collected_by_id': current_employee.id if current_employee else False,
        }
        
        self.env['police.evidence'].create(evidence_vals)


