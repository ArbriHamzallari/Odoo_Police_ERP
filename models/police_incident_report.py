# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import datetime


class PoliceIncidentReport(models.Model):
    _name = 'police.incident.report'
    _description = 'Incident Report'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Report Number', required=True, copy=False, readonly=True, index=True, default='New')
    reporter_partner_id = fields.Many2one('res.partner', string='Reporter (Partner)', ondelete='set null')
    reporter_name = fields.Char(string='Reporter Name')
    reporter_phone = fields.Char(string='Reporter Phone')
    reporter_email = fields.Char(string='Reporter Email')
    reporter_type = fields.Selection([
        ('victim', 'Victim'),
        ('witness', 'Witness'),
        ('anonymous', 'Anonymous'),
    ], string='Reporter Type', default='witness')
    description = fields.Text(string='Description', required=True)
    category_id = fields.Many2one('police.incident.category', string='Category', ondelete='set null')
    police_category = fields.Selection([
        ('traffic', 'Traffic Police (Policia Rrugore)'),
        ('order', 'Public Order Police (Policia e Rendit)'),
        ('eagles', 'Eagles / Shqiponjat')
    ], string='Police Category', readonly=True, compute='_compute_police_category', store=True,
       help='Auto-filled based on incident category')
    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ], string='Priority', default='medium')
    reported_at = fields.Datetime(string='Reported At', required=True, default=fields.Datetime.now)
    location_id = fields.Many2one('police.location', string='Location', ondelete='restrict')
    district_id = fields.Many2one('police.district', string='District', related='location_id.district_id', store=True, readonly=True)
    hq_id = fields.Many2one('police.hq', string='Nearest HQ', compute='_compute_nearest_hq', store=True)
    
    # Direct coordinates (alternative to location_id)
    incident_lat = fields.Float(string='Incident Latitude', digits=(10, 7))
    incident_lng = fields.Float(string='Incident Longitude', digits=(10, 7))
    
    # Medical/Forensics triggers
    victims_present = fields.Boolean(string='Victims Present', default=False)
    injury_possible = fields.Boolean(string='Injury Possible', default=False)
    forensics_needed = fields.Boolean(string='Forensics Needed', default=False)
    needs_medical_help = fields.Boolean(string='Needs Medical Help', compute='_compute_needs_medical_help', store=False)
    needs_forensics = fields.Boolean(string='Needs Forensics', compute='_compute_needs_forensics', store=False)
    
    state = fields.Selection([
        ('new', 'New'),
        ('confirmed', 'Confirmed & Dispatched'),
        ('rejected', 'Rejected'),
        ('closed', 'Closed'),
    ], string='State', default='new', tracking=True)
    case_id = fields.Many2one('police.case', string='Case', readonly=True, copy=False)
    
    dispatch_assignment_ids = fields.One2many('police.dispatch.assignment', string='Dispatch Assignments', compute='_compute_dispatch_assignments')
    
    @api.depends('case_id', 'case_id.dispatch_assignment_ids')
    def _compute_dispatch_assignments(self):
        for record in self:
            if record.case_id:
                record.dispatch_assignment_ids = record.case_id.dispatch_assignment_ids
            else:
                record.dispatch_assignment_ids = False
    medical_request_ids = fields.One2many('police.medical.request', string='Medical Requests', compute='_compute_medical_forensics_requests')
    forensics_request_ids = fields.One2many('police.forensics.request', string='Forensics Requests', compute='_compute_medical_forensics_requests')
    
    @api.depends('case_id', 'case_id.medical_request_ids', 'case_id.forensics_request_ids')
    def _compute_medical_forensics_requests(self):
        for record in self:
            if record.case_id:
                record.medical_request_ids = record.case_id.medical_request_ids
                record.forensics_request_ids = record.case_id.forensics_request_ids
            else:
                record.medical_request_ids = False
                record.forensics_request_ids = False

    @api.depends('victims_present', 'injury_possible', 'priority')
    def _compute_needs_medical_help(self):
        for record in self:
            record.needs_medical_help = (
                record.victims_present or 
                record.injury_possible or 
                record.priority in ['high', 'urgent']
            )
    
    @api.depends('category_id', 'forensics_needed')
    def _compute_needs_forensics(self):
        for record in self:
            forensics_categories = ['burglary', 'homicide', 'weapon', 'drugs']
            category_code = record.category_id.code.lower() if record.category_id else ''
            record.needs_forensics = (
                record.forensics_needed or
                any(cat in category_code for cat in forensics_categories)
            )
    
    @api.depends('category_id', 'category_id.police_category')
    def _compute_police_category(self):
        """Auto-fill police category based on selected incident category"""
        for record in self:
            if record.category_id and record.category_id.police_category:
                record.police_category = record.category_id.police_category
            else:
                record.police_category = False
    
    @api.depends('incident_lat', 'incident_lng', 'location_id', 'district_id')
    def _compute_nearest_hq(self):
        """Auto-fill HQ based on location → HQ or district → HQ, fallback to nearest by distance"""
        for record in self:
            hq = False
            
            # Priority 1: Try to get HQ from location (if location has HQ relationship)
            # Note: police.location doesn't have direct HQ field, so we use district
            
            # Priority 2: Get HQ from district
            if record.district_id:
                # Find HQ in the same district
                hqs_in_district = self.env['police.hq'].search([
                    ('district_id', '=', record.district_id.id),
                    ('active', '=', True),
                ], limit=1)
                if hqs_in_district:
                    hq = hqs_in_district[0]
            
            # Priority 3: Fallback to nearest HQ by distance (if coordinates available)
            if not hq:
                lat = record.incident_lat or (record.location_id.lat if record.location_id else None)
                lng = record.incident_lng or (record.location_id.lng if record.location_id else None)
                
                if lat and lng:
                    hqs = self.env['police.hq'].search([('active', '=', True)])
                    if hqs:
                        from .utils import haversine_distance
                        nearest_hq = None
                        min_dist = float('inf')
                        for hq_candidate in hqs:
                            dist = haversine_distance(lat, lng, hq_candidate.lat, hq_candidate.lng)
                            if dist < min_dist:
                                min_dist = dist
                                nearest_hq = hq_candidate
                        hq = nearest_hq
            
            record.hq_id = hq.id if hq else False
    
    @api.onchange('location_id')
    def _onchange_location_id(self):
        """Auto-fill district and HQ when location is selected"""
        if self.location_id:
            # District is already related, so it auto-updates
            # HQ will be computed via _compute_nearest_hq
            # But we can trigger it manually here for immediate UI update
            if self.location_id.district_id:
                # Try to get HQ from district first
                hqs_in_district = self.env['police.hq'].search([
                    ('district_id', '=', self.location_id.district_id.id),
                    ('active', '=', True),
                ], limit=1)
                if hqs_in_district:
                    self.hq_id = hqs_in_district[0]
                elif self.location_id.lat and self.location_id.lng:
                    # Fallback to nearest by distance
                    self.incident_lat = self.location_id.lat
                    self.incident_lng = self.location_id.lng
    
    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('police.incident.report') or 'New'
        result = super(PoliceIncidentReport, self).create(vals)
        # Ensure HQ is set if location/district is provided
        if not result.hq_id and (result.location_id or result.district_id):
            result._compute_nearest_hq()
        return result
    
    def write(self, vals):
        """Override write to ensure HQ is updated when location/district changes"""
        result = super(PoliceIncidentReport, self).write(vals)
        if 'location_id' in vals or 'district_id' in vals or 'incident_lat' in vals or 'incident_lng' in vals:
            # Recompute HQ
            for record in self:
                record._compute_nearest_hq()
        return result

    def action_confirm_and_dispatch(self):
        """Main automation: Create case, dispatch officers, create medical/forensics requests"""
        for record in self:
            if record.state != 'new':
                continue
            
            # Step 1: Auto-create case
            case = record._auto_create_case()
            
            # Step 2: Auto-dispatch officers (this will update state to 'confirmed' if officers are dispatched)
            record._auto_dispatch_officers(case)
            
            # Step 3: Create medical request if needed
            if record.needs_medical_help:
                record._create_medical_request(case)
            
            # Step 4: Create forensics request if needed
            if record.needs_forensics:
                record._create_forensics_request(case)
            
            # If state is still 'new' (no officers dispatched), update to confirmed anyway
            # but with a warning message
            if record.state == 'new':
                record.write({'state': 'confirmed'})
                record.message_post(body=_('Case created but no officers were automatically dispatched. Manual dispatch required.'))
    
    def _auto_create_case(self):
        """Auto-create case from incident"""
        case_vals = {
            'incident_id': self.id,
            'category_id': self.category_id.id,
            'priority': self.priority,
            'location_id': self.location_id.id,
            'opened_at': fields.Datetime.now(),
            'state': 'open',
            'title': f"Case from {self.name}",
        }
        return self.env['police.case'].create(case_vals)
    
    def _auto_dispatch_officers(self, case):
        """Auto-dispatch officers based on police category from incident category"""
        # Step 1: Determine police category from incident.category_id.police_category
        if not self.category_id or not self.category_id.police_category:
            # No police category set - show warning but don't block
            self.message_post(body=_('Warning: No police category set for incident category. Manual dispatch may be required.'))
            return
        
        police_category_type = self.category_id.police_category
        
        # Map police_category selection to police.category category_type
        category_type_map = {
            'traffic': 'traffic',
            'order': 'public_order',
            'eagles': 'eagles'
        }
        target_category_type = category_type_map.get(police_category_type)
        
        if not target_category_type:
            self.message_post(body=_('Warning: Invalid police category mapping. Manual dispatch may be required.'))
            return
        
        # Find police category by type
        police_category = self.env['police.category'].search([
            ('category_type', '=', target_category_type),
            ('active', '=', True),
        ], limit=1)
        
        if not police_category:
            self.message_post(body=_('Warning: No active police category found for type %s. Manual dispatch may be required.') % target_category_type)
            return
        
        # Step 2: Find eligible officers
        # - on_shift = True (check attendance)
        # - not assigned to active cases
        # - matching police category
        eligible_officers = self._find_eligible_officers(police_category)
        
        # Step 3: Dispatch count based on priority
        dispatch_counts = {
            'low': 2,
            'medium': 4,
            'high': 6,
            'urgent': 6,  # Same as high
        }
        required_count = dispatch_counts.get(self.priority, 4)
        
        # Step 4: Select officers (sort by least active assignments, then by ID)
        selected_officers = self._select_officers_for_dispatch(eligible_officers, required_count)
        
        # Step 5: Create dispatch assignments
        dispatched_count = 0
        lat = self.incident_lat or (self.location_id.lat if self.location_id else None)
        lng = self.incident_lng or (self.location_id.lng if self.location_id else None)
        
        for officer in selected_officers:
            self._create_dispatch_assignment(case, officer, lat, lng)
            dispatched_count += 1
        
        # Step 6: Update incident state and show message
        if dispatched_count > 0:
            self.write({'state': 'confirmed'})
            self.message_post(body=_('Successfully dispatched %d officer(s) for %s priority incident.') % (dispatched_count, self.priority))
        else:
            # Show warning with actual number found
            found_count = len(eligible_officers)
            if found_count == 0:
                self.message_post(body=_('Warning: No eligible officers found. Officers must be ON SHIFT, FREE (not assigned to active cases), and belong to %s category.') % police_category.name)
            else:
                self.message_post(body=_('Warning: Only %d eligible officer(s) found, but %d required for %s priority. Dispatched %d officer(s).') % (found_count, required_count, self.priority, dispatched_count))
    
    def _find_eligible_officers(self, police_category):
        """Find eligible officers: ON SHIFT, FREE (not assigned to active cases), matching police category"""
        # Get officers in the correct police category
        officers = self.env['hr.employee'].search([
            ('is_officer', '=', True),
            ('police_category_id', '=', police_category.id),
        ])
        
        # Filter: ON SHIFT (check attendance - has check_in but no check_out)
        today = fields.Date.today()
        on_shift_officers = []
        for officer in officers:
            # Check if officer has active attendance (checked in but not checked out)
            active_attendance = self.env['hr.attendance'].search([
                ('employee_id', '=', officer.id),
                ('check_in', '!=', False),
                ('check_out', '=', False),
            ], limit=1)
            
            if active_attendance:
                on_shift_officers.append(officer)
        
        # Filter: FREE (not assigned to active cases)
        # An officer is "free" if they have no dispatch assignments in active cases
        free_officers = []
        for officer in on_shift_officers:
            # Check for active dispatch assignments (not completed or cancelled)
            active_assignments = self.env['police.dispatch.assignment'].search([
                ('officer_id', '=', officer.id),
                ('state', 'not in', ['completed', 'cancelled']),
            ])
            
            # Check if any of these assignments are for active cases
            has_active_case = False
            for assignment in active_assignments:
                if assignment.case_id and assignment.case_id.state != 'closed':
                    has_active_case = True
                    break
            
            if not has_active_case:
                free_officers.append(officer)
        
        return free_officers
    
    def _select_officers_for_dispatch(self, eligible_officers, required_count):
        """Select officers for dispatch: sort by least active assignments, then by ID"""
        if not eligible_officers:
            return []
        
        # Count active assignments per officer
        officers_with_count = []
        for officer in eligible_officers:
            # Count all dispatch assignments (regardless of state) for workload balancing
            assignment_count = self.env['police.dispatch.assignment'].search_count([
                ('officer_id', '=', officer.id),
                ('state', 'not in', ['completed', 'cancelled']),
            ])
            officers_with_count.append((assignment_count, officer.id, officer))
        
        # Sort by: least assignments first, then by ID
        officers_with_count.sort(key=lambda x: (x[0], x[1]))
        
        # Return up to required_count officers
        selected = [o for _, _, o in officers_with_count[:required_count]]
        return selected
    
    def _create_dispatch_assignment(self, case, officer, incident_lat, incident_lng):
        """Create dispatch assignment for an officer"""
        from .utils import haversine_distance
        import math
        
        # Calculate distance (use 0 if coordinates not available)
        distance_km = 0.0
        if incident_lat and incident_lng:
            if officer.current_lat and officer.current_lng:
                distance_km = haversine_distance(incident_lat, incident_lng, officer.current_lat, officer.current_lng)
            elif officer.hq_id and officer.hq_id.lat and officer.hq_id.lng:
                distance_km = haversine_distance(incident_lat, incident_lng, officer.hq_id.lat, officer.hq_id.lng)
        
        # Handle invalid distance values (infinity, NaN, or negative)
        if not distance_km or not math.isfinite(distance_km) or distance_km < 0:
            distance_km = 0.0
        
        # Estimate ETA (assume 60 km/h average)
        # If distance is 0 or invalid, use default 15 minutes
        if distance_km > 0:
            eta_minutes = int((distance_km / 60.0) * 60)
            # Ensure ETA is at least 1 minute and reasonable (max 120 minutes)
            eta_minutes = max(1, min(eta_minutes, 120))
        else:
            eta_minutes = 15
        
        assignment = self.env['police.dispatch.assignment'].create({
            'case_id': case.id,
            'officer_id': officer.id,
            'distance_km': distance_km,
            'eta_minutes': eta_minutes,
            'dispatch_time': fields.Datetime.now(),
            'state': 'dispatched',
        })
        
        # Update officer status
        officer.write({'current_status': 'dispatched'})
        
        # Notify officer
        if officer.user_id:
            assignment.activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=officer.user_id.id,
                summary=f'Dispatch Assignment: {case.name}',
                note=f'You have been dispatched to incident {self.name}. Distance: {distance_km:.2f} km, ETA: {eta_minutes} minutes.'
            )
        
        return assignment
    
    def _create_medical_request(self, case):
        """Create medical request if not existing, auto-fill all fields"""
        # Check if request already exists
        existing = self.env['police.medical.request'].search([
            ('case_id', '=', case.id),
            ('state', '!=', 'cancelled'),
        ], limit=1)
        
        if existing:
            return existing
        
        lat = self.incident_lat or (self.location_id.lat if self.location_id else None)
        lng = self.incident_lng or (self.location_id.lng if self.location_id else None)
        
        medical_request = self.env['police.medical.request'].create({
            'case_id': case.id,
            'location_lat': lat,
            'location_lng': lng,
            'location_address': self.location_id.address if self.location_id else '',
            'state': 'requested',  # Auto-transitions: created → requested
        })
        
        # Notify medical dispatch group (simplified: create activity)
        self._create_activity_for_group('Medical Dispatch', f'Medical assistance requested for {self.name}')
        
        return medical_request
    
    def _create_forensics_request(self, case):
        """Create forensics request if not existing, auto-fill all fields"""
        # Check if request already exists
        existing = self.env['police.forensics.request'].search([
            ('case_id', '=', case.id),
            ('state', '!=', 'cancelled'),
        ], limit=1)
        
        if existing:
            return existing
        
        forensics_request = self.env['police.forensics.request'].create({
            'case_id': case.id,
            'state': 'requested',  # Auto-transitions: created → requested
        })
        
        # Notify forensics team
        self._create_activity_for_group('Forensics Team', f'Forensics requested for {self.name}')
        
        return forensics_request
    
    def _create_sergeant_activity(self, category, message):
        """Create activity for sergeant when automation cannot decide"""
        # Find sergeant for category in nearest HQ
        if not self.hq_id:
            return
        
        sergeant = False
        if category.category_type == 'traffic':
            sergeant = self.hq_id.sergeant_traffic_id
        elif category.category_type == 'public_order':
            sergeant = self.hq_id.sergeant_public_order_id
        elif category.category_type == 'eagles':
            sergeant = self.hq_id.sergeant_eagles_id
        
        if sergeant and sergeant.user_id:
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=sergeant.user_id.id,
                summary=f'Dispatch Decision Required: {self.name}',
                note=message
            )
    
    def _create_fallback_activity(self, message):
        """Create activity for dispatcher when automation fails"""
        # Find dispatcher group users (simplified: use admin or first user)
        dispatcher_users = self.env['res.users'].search([('groups_id.name', 'ilike', 'Dispatcher')], limit=5)
        if not dispatcher_users:
            dispatcher_users = self.env['res.users'].search([], limit=1)
        
        for user in dispatcher_users:
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=user.id,
                summary=f'Manual Dispatch Required: {self.name}',
                note=message
            )
    
    def _create_activity_for_group(self, group_name, message):
        """Helper to create activity for users in a group"""
        users = self.env['res.users'].search([('groups_id.name', 'ilike', group_name)], limit=5)
        for user in users:
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=user.id,
                summary=group_name,
                note=message
            )

    def action_reject(self):
        self.write({'state': 'rejected'})
    
    def action_view_case(self):
        """Open related case"""
        self.ensure_one()
        if not self.case_id:
            return False
        return {
            'type': 'ir.actions.act_window',
            'name': 'Case',
            'res_model': 'police.case',
            'res_id': self.case_id.id,
            'view_mode': 'form',
            'target': 'current',
        }


