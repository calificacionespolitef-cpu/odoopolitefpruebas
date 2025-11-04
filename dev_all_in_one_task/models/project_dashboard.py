# -*- coding: utf-8 -*-
##############################################################################
#
#    OpenERP, Open Source Management Solution
#    Copyright (C) 2015 DevIntelle Consulting Service Pvt.Ltd (<http://www.devintellecs.com>).
#
#    For Module Support : devintelle@gmail.com  or Skype : devintelle
#
##############################################################################

from odoo import models, fields, api, _
# import datetime
# from datetime import datetime
from dateutil.relativedelta import relativedelta
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT
import itertools
from operator import itemgetter
import operator
from datetime import date,datetime, timedelta

class ProjectDashboard(models.Model):
    _inherit = 'project.task'

    @api.model
    def load_project_data(self, vals={}):
        all_color_list = ['rgba(136, 67, 149, 0.4)','rgba(217, 254, 67, 0.7)','rgba(140, 120, 5, 0.5)','rgba(240, 128, 128, 0.5)',
                           'rgba(139, 134, 243, 0.5)','rgba(241, 181, 31, 0.8)','rgba(14, 144, 148, 0.4)','rgba(254, 94, 178, 0.5)',
                           'rgba(95, 247, 252 , 0.5)','rgba(255, 99, 71, 0.4','rgba(148, 39, 14, 0.4)','rgba(149, 156, 158, 0.4)',
                           'rgba(69, 80, 82, 0.4)','rgba(224, 5, 52, 0.4)','rgba(90, 120, 232, 0.4)','rgba(189, 90, 232, 0.4)',
                           'rgba(156, 140, 184,0.5)', 'rgba(247, 228, 99, 0.8)', 'rgba(216, 148, 224, 0.6)']
        project_color_list = ['rgba(186, 224, 137, 0.9)','rgba(79, 75, 71, 0.5)','rgba(237, 119, 95, 0.6)','rgba(199, 192, 133, 0.9)',
                        'rgba(140, 185, 230, 0.5)','rgba(230, 140, 189, 0.8)','rgba(14, 144, 148, 0.4)','rgba(254, 94, 178, 0.5)',
                        'rgba(95, 247, 252 , 0.5)','rgba(255, 99, 71, 0.4','rgba(148, 39, 14, 0.4)','rgba(149, 156, 158, 0.4)',
                        'rgba(69, 80, 82, 0.4)','rgba(224, 5, 52, 0.4)','rgba(90, 120, 232, 0.4)','rgba(189, 90, 232, 0.4)',
                        'rgba(240, 128, 128, 0.3)','rgba(241, 181, 31, 0.7)', 'rgba(136, 67, 149, 0.3)','rgba(240, 128, 128, 0.2)']
        deadline_color_list = ['rgba(156, 140, 184,0.5)', 'rgba(247, 228, 99, 0.8)', 'rgba(216, 148, 224, 0.6)']
        
        today = date.today()
        
        user_val = vals.get('user_id')
        partner_val = vals.get('partner_id')
        project_val = vals.get('project_id')
        date_val = vals.get('date_opt')
        custom_s_date_val=vals.get('start_date')
        custom_e_date_val = vals.get('end_date')
        
        task_domain = []
        overdue_domain = []
        project_domain = []
        activity_domain = []
        
        if date_val == 0:
            task_domain += [('date_deadline', '>=', today),('date_deadline', '<=', today)]
            overdue_domain += [('date_deadline', '<', today)]
            project_domain += [('date', '>=', today),('date', '<=', today)]
            activity_domain += [('date_deadline', '>=', today),('date_deadline', '<=', today)]
        
        if date_val and date_val != "all":
            duration = int(date_val)
            filter_date = today - timedelta(days=duration)
            if duration == 0:
                task_domain += [('date_deadline', '>=', today),('date_deadline', '<=', today)]
                overdue_domain += [('date_deadline', '<', today)]
                project_domain += [('date', '>=', today),('date', '<=', today)]
                activity_domain += [('date_deadline', '>=', today),('date_deadline', '<=', today)]
            
            else:
                task_domain += [('date_deadline', '>=', filter_date), ('date_deadline', '<=', today)]
                overdue_domain += [('date_deadline', '>=', filter_date), ('date_deadline', '<', today)]
                project_domain += [('date', '>=', filter_date), ('date', '<=', today)]
                activity_domain += [('date_deadline', '>=', filter_date), ('date_deadline', '<=', today)]
        
        elif date_val == "all":
            overdue_domain += [('date_deadline', '<', today)]
        
        elif custom_s_date_val and custom_e_date_val and date_val != "all":
            start_date = custom_s_date_val
            end_date= custom_e_date_val
            task_domain += [('date_deadline', '>=', start_date), ('date_deadline', '<=', end_date)]
            overdue_domain += [('date_deadline', '>=', start_date), ('date_deadline', '<=', end_date)]
            project_domain += [('date', '>=', start_date), ('date', '<=', end_date)]
            activity_domain += [('date_deadline', '>=', start_date), ('date_deadline', '<=', end_date)]
           
        elif date_val != "all":
            task_domain += [('date_deadline', '>=', today),('date_deadline', '<=', today)]
            overdue_domain += [('date_deadline', '<', today)]
            project_domain += [('date', '>=', today),('date', '<=', today)]
            activity_domain += [('date_deadline', '>=', today),('date_deadline', '<=', today)]
            
        if user_val and user_val != 'all':
            user_id = int(user_val)
            task_domain += [('user_id','=',user_id)]
            overdue_domain += [('user_id','=',user_id)]
            project_domain += [('user_id','=',user_id)]
            activity_domain += [('user_id','=',user_id)]
        
        if partner_val and partner_val != 'all':
            partner_id = int(partner_val)
            task_domain += [('partner_id','=',partner_id)]
            overdue_domain += [('partner_id','=',partner_id)]
            project_domain += [('partner_id','=',partner_id)]

        if project_val and project_val != 'all':
            project_id = int(project_val)
            task_domain += [('project_id','=',project_id)]
            overdue_domain += [('project_id','=',project_id)]
            project_domain += [('id','=',project_id)]
            
        uid = self.env.user.id    
        total_task_data = self.env['project.task'].search([('user_id', '=', uid)]  + task_domain).ids
        total_project_data = self.env['project.project'].search(project_domain).ids
        active_task_data = self.env['project.task'].search(task_domain).ids
        myoverdue_task_data = self.env['project.task'].search([('user_id', '=', uid)] + overdue_domain).ids
        overdue_task_data = self.env['project.task'].search(overdue_domain).ids
        today_task = self.env['project.task'].search(task_domain)
        today_task_data = []

        for task in today_task:
            # Ensure date_deadline exists and is a valid datetime
            if task.date_deadline:
                task_date = task.date_deadline
                if task_date == today:
                    today_task_data.append(task)

        # =======11 task deadline chart 11=============
        overdue_count = 0
        today_count = 0
        upcoming_count = 0

        # Fetch all project tasks with deadline information
        project_tasks = self.env['project.task'].search(task_domain)  # Only tasks with deadlines

        # Initialize lists to store task IDs for each category
        overdue_task_ids = []
        today_task_ids = []
        upcoming_task_ids = []

        for task in project_tasks:
            deadline = task.date_deadline
            if deadline:
            
                if deadline < today:
                    overdue_count += 1
                    overdue_task_ids.append(task.id)
                if deadline == today:
                    today_count += 1
                    today_task_ids.append(task.id)
                elif deadline > today:
                    upcoming_count += 1
                    upcoming_task_ids.append(task.id)
            
        # Update the chart data to show raw counts instead of percentages
        task_deadline_chart_data = {
            'labels': ['Overdue','Today' , 'Upcoming'],
            'datasets': [{
                'label': "Task Deadlines",
                'data': [overdue_count, today_count, upcoming_count],  # Raw counts instead of percentages
                'backgroundColor': deadline_color_list,  # Colors matching the image
                'detail': [overdue_task_ids, today_task_ids, upcoming_task_ids],  # Add task IDs
            }]
        }

        # =========22 task by stages 22============
        repeated_stages = []
        repeated_stages_chart = []
        stages_task_repeat_time = []

        # Fetch project task data with project_id and name
        project_task = self.env['project.task'].search_read(task_domain, fields=['stage_id', 'name', 'id'])

        # Sorting by project_id, handling None values
        n_lines = sorted(project_task, key=lambda x: x['stage_id'][0] if x['stage_id'] else float('inf'))

        groups = itertools.groupby(n_lines, key=operator.itemgetter('stage_id'))
        lines = [{'stage_id': k, 'values': [x for x in v]} for k, v in groups if k] #filter out None project_id groups

        stage_ids_lst = []
        for x in lines:
            stage_id_lst = []
            for id in x['values']:
                stage_id_lst.append(id['id'])
            stage_ids_lst.append(stage_id_lst)

        stage_ids_lst = sorted(stage_ids_lst, key=lambda x: len(x), reverse=True)

        for line in lines:
            repeated_stages.append(
                {'stage': line.get('stage_id')[1], 'repeated_time': len(line.get('values'))})

        repeated_stages = sorted(repeated_stages, key=lambda i: i['repeated_time'], reverse=True)

        for rep_customer_data in repeated_stages:
            repeated_stages_chart.append(rep_customer_data.get('stage'))
            stages_task_repeat_time.append(rep_customer_data.get('repeated_time'))

        stages_chart_data = {
            'labels': repeated_stages_chart,
            'datasets': [{
                'label': "Total Stages",
                'backgroundColor': all_color_list[:len(repeated_stages_chart)],
                'data': stages_task_repeat_time,
                'detail': stage_ids_lst
            }]
        }

        # ========33 task by projects 33============
        repeated_project = []
        repeated_project_chart = []
        project_task_repeat_time = []

        # Fetch project task data with project_id and name
        project_task = self.env['project.task'].search_read(task_domain, fields=['project_id', 'name', 'id'])

        # Sorting by project_id, handling None values
        n_lines = sorted(project_task, key=lambda x: x['project_id'][0] if x['project_id'] else float('inf'))

        groups = itertools.groupby(n_lines, key=operator.itemgetter('project_id'))
        lines = [{'project_id': k, 'values': [x for x in v]} for k, v in groups if k] #filter out None project_id groups

        project_ids_lst = []
        for x in lines:
            project_id_lst = []
            for id in x['values']:
                project_id_lst.append(id['id'])
            project_ids_lst.append(project_id_lst)

        project_ids_lst = sorted(project_ids_lst, key=lambda x: len(x), reverse=True)

        for line in lines:
            repeated_project.append(
                {'project': line.get('project_id')[1], 'repeated_time': len(line.get('values'))})

        repeated_project = sorted(repeated_project, key=lambda i: i['repeated_time'], reverse=True)

        for rep_customer_data in repeated_project:
            repeated_project_chart.append(rep_customer_data.get('project'))
            project_task_repeat_time.append(rep_customer_data.get('repeated_time'))

       
        project_chart_data = {
            'labels': repeated_project_chart,
            'datasets': [{
                'label': "Total Projects",
                'backgroundColor': project_color_list[:len(repeated_project_chart)],
                'data': project_task_repeat_time,
                'detail': project_ids_lst
            }]
        }

        # =========44 display current month 44===========
        first_day = today.replace(day=1)
        last_day = (first_day.replace(month=first_day.month + 1) - timedelta(days=1))

        # Generate the dates for the month
        dates = [first_day + timedelta(days=i) for i in range((last_day - first_day).days + 1)]
        date_strings = [date.strftime('%d %b') for date in dates]

        # Initialize hours data with 0 and timesheet IDs for each day
        hours = [0] * len(dates)
        timesheet_ids_by_day = [[] for _ in range(len(dates))]  # List to store IDs for each day

        # Fetch timesheet lines for the current month
        timesheet_lines = self.env['account.analytic.line'].search([('date', '>=', first_day),('date', '<=', last_day)] )

        # Aggregate hours and store timesheet IDs for each day
        for line in timesheet_lines:
            day_index = (line.date - first_day).days
            if 0 <= day_index < len(hours):
                hours[day_index] += line.unit_amount 
                timesheet_ids_by_day[day_index].append(line.id) # Store Timesheet ID

        # Create the chart data structure
        timesheet_chart_data = {
            'labels': date_strings,
            'datasets': [{
                'label': "Timesheet Hours",
                'data': hours,
                'borderColor': 'blue',
                'fill': True,
                'pointBackgroundColor': 'white',
                'detail': timesheet_ids_by_day,  # Add the timesheet IDs
            }]
        }

        # ==========55 priority chart 55============
        low = []
        high = []
        priority_data = self.env['project.task'].search(task_domain)
        for p_data in priority_data:
            if p_data.priority == '0':
                low.append(p_data['id'])
            if p_data.priority == '1':
                high.append(p_data['id'])
            
        
        priority_label = ['Low','High']
        priority_value = [len(low),len(high)]
        priority_counting_ids = [low,high]

        task_priority_chart_data = {
            'labels': priority_label,
            'datasets': [{
                'label': "Priority",
                'backgroundColor': all_color_list[:len(priority_label)],
                'data': priority_value,
                'detail' : priority_counting_ids
            }]
        }

        # ========project table list===========
        low = []
        high = []                
        new_task_list = self.env['project.task'].search_read(task_domain ,fields=['name','project_id','priority','date_deadline'],
                                                                            order="date_deadline Asc")
                     
        
        activity_task_list = self.env['mail.activity'].search_read([ ('res_model', '=', 'project.task')] + activity_domain,
                                                                      fields=['res_name', 'activity_type_id', 'summary','date_deadline'],
                                                                       order="date_deadline desc")
        
        for activity in activity_task_list:
            if activity['date_deadline']:
                # Convert the date to the required format directly using strftime
                original_date = activity['date_deadline']
                formatted_date = original_date.strftime('%d-%m-%Y')  # directly formatting the date object
                activity['date_deadline'] = formatted_date

        
        return{
            'total_task_data': total_task_data,
            'total_project_data': total_project_data,
            'active_task_data': active_task_data,
            'myoverdue_task_data': myoverdue_task_data,
            'overdue_task_data': overdue_task_data,
            'today_task_data': [task.id for task in today_task_data],
            'task_deadline_chart_data': task_deadline_chart_data,
            'stages_chart_data': stages_chart_data,
            'project_chart_data': project_chart_data,
            'timesheet_chart_data': timesheet_chart_data,
            'task_priority_chart_data': task_priority_chart_data,
            'new_task_list': new_task_list,
            'activity_task_list': activity_task_list,
        }
    
    @api.model
    def load_project_filters(self):
        return{
            'users': self.env['res.users'].sudo().search_read([("share", "=", False)],['name']),
            'partners': self.env['res.partner'].sudo().search_read([],['name']),
            'projects': self.env['project.project'].sudo().search_read([],['name']),
            'user_name' : self.env.user.name,
            'user_img' :self.env.user.image_1920
        }