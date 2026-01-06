# -*- coding: utf-8 -*-
{
    'name': 'Smart Police ERP',
    'version': '17.0.1.0.0',
    'category': 'Services',
    'summary': 'Complete Police Management System for Odoo 17',
    'description': """
Smart Police ERP
================
A comprehensive police management system including:
- Geography management (Districts, Locations)
- Incident reporting and categorization
- Case management with tasks and evidence
- Staff management with ranks, shifts, and rosters
- Patrol management with routes and GPS tracking
- Asset management with assignments and maintenance
- Analytics and hotspot detection
    """,
    'author': 'Police ERP Team',
    'website': 'https://www.example.com',
    'depends': ['base', 'mail', 'hr', 'hr_attendance', 'maintenance', 'fleet'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/sequences.xml',
        'data/ir_cron.xml',
        'views/organization_views.xml',
        'views/geography_views.xml',
        'views/incident_views.xml',
        'views/case_views.xml',
        'views/dispatch_views.xml',
        'views/staff_views.xml',
        'views/patrol_views.xml',
        'views/patrol_recommendation_views.xml',
        'views/asset_views.xml',
        'views/analytics_views.xml',
        'views/menu.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}


