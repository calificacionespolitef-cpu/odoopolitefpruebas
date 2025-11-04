# -*- coding: utf-8 -*-
##############################################################################
#
#    OpenERP, Open Source Management Solution
#    Copyright (C) 2015 DevIntelle Consulting Service Pvt.Ltd (<http://www.devintellecs.com>).
#
#    For Module Support : devintelle@gmail.com  or Skype : devintelle
#
##############################################################################

{
    'name': 'All in One Task Management',
    'version': '14.0.1.0',
    'sequence': 1,
    'category': 'Generic Modules/Project',
    'description':
        """
All in One Task Management Odoo app simplifies task management and boosts team collaboration. It offers an intuitive dashboard for tracking tasks, project templates, task checklists, and custom fields. Users can assign and manage tasks easily, set priorities, track time with a built-in timer, and receive deadline reminders. With task number assignments, quick editing, sub-task alerts, and email integration, this app ensures smooth workflow management. The app also offers automatic task assignment, mass updates, task meeting creation, overdue reminders, and timesheet reminders, making it an efficient tool for any team.

All in One Task Management Odoo Task Management Task Dashboard Odoo Task Templates Odoo Odoo Task Priorities Task Checklist Odoo Task Timer Odoo Project Task Reporting Odoo Subtask Alerts Odoo Task Deadline Reminders Odoo Task Assignee Updates Odoo Odoo Workflow Management Task Quick Edit Odoo Odoo Task Management App Odoo Task Automation Task Management for Teams Odoo.

Odoo All-in-One Task Management and Project Management application transforms how you handle daily work with practical tools anyone can use. The Advanced Task Dashboard gives you an overview of all your tasks, making management easy. You can save time and create functions with features like Automatic User Assignment, Task Templates, and Task Unique Numbers. You can easily track tasks with Task Checklist, Sub-tasks Closing Alerts, and Task Timer Logs, while Bulk Updates and Task Quick Edit provide smooth updates.

Stay on top of your work with Task Priority, Project and Task Deadline Reminders, and Overdue Alerts. You can create tasks directly from leads, meetings, or emails and update assignees. Task Custom Fields allow you to tailor the system to fit your unique workflow, while Task Timesheet Reminders provide accurate time tracking. Additionally, Task Reporting and easy sharing options via email keep everyone in the loop. This all-in-one task management software solution has complex workflows, helping teams work more efficiently and organize everything in a single platform.
    """,
    'summary': 'Odoo All in one Task Management All in one Task Management Odoo Task Management Task Management Task Dashboard Odoo Task Templates Odoo Task Priorities Task Checklist Odoo Task Timer Odoo  Project Task Reporting Odoo task management software best task management app Subtask Alerts Odoo Odoo Task Deadline Reminders Odoo Task Assignee Updates Odoo Workflow Management Task Quick Edit Odoo Odoo Task Management App Odoo Task Automation Task Management for Teams Odoo All in One Project Management PMS Project Task Management project tracking software task app task tracker project tracking software best task management software team task management project tracking tools project management system',
    'depends': ['project','hr_timesheet','mail','crm','calendar'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/email_template_task_overdue_reminder.xml',
        'data/cron_task_overdue_reminder.xml',
        'data/cron_task_reminder.xml',
        'wizard/task_from_lead_view.xml',  
        'wizard/update_project.xml',
        'wizard/create_subtasks.xml',
        'wizard/meeting_from_task_view.xml',
        'wizard/task_quick_edit.xml',
        'wizard/end_Task_view.xml',
        'wizard/import_task_checklist_view.xml',
        'views/task_checklist_view.xml',
        'views/calendar_event_view.xml',
        'views/task_template_view.xml',
        'report/template_task_report.xml',
        'report/menu_task_report.xml',
        'views/res_config_settings.xml',
        'data/project_seq_view.xml',
        'data/task_seq_view.xml',
        'views/project_view.xml',
        'views/task_view.xml',      
        'views/task_custom_fields.xml',
        'views/create_task_lead_view.xml',
        'views/dashboard.xml',
        ],
    'demo': [],
    'test': [],
    'css': [],
    'qweb': ['static/src/xml/project_dashboard_templates.xml'],
    'js': [],
    'images': ['images/main_screenshot.gif'],
    'installable': True,
    'application': True,
    'auto_install': False,
    
    #author and support Details
    'author': 'DevIntelle Consulting Service Pvt.Ltd',
    'website': 'https://www.devintellecs.com',    
    'maintainer': 'DevIntelle Consulting Service Pvt.Ltd', 
    'support': 'devintelle@gmail.com',
    'price':59.0,
    'currency':'EUR',
    #'live_test_url':'https://youtu.be/A5kEBboAh_k',
    'pre_init_hook' :'pre_init_check',
}

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
