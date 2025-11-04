odoo.define('dev_all_in_one_task.main', function (require) {
    "use strict";
        var AbstractAction = require('web.AbstractAction');
        var session = require('web.session');
        var rpc = require('web.rpc');
        var utils = require('web.utils');
        var Dialog = require('web.Dialog');
        var time = require('web.time');
        var datepicker = require('web.datepicker');
        var round_di = utils.round_decimals;
        var core = require('web.core');
        var QWeb = core.qweb;
        var _t = core._t;
        var self = this;
        
        var ProjectDashboard = AbstractAction.extend( {
            title: core._t('Project Dashboard'),
            template: 'ProjectDashboardAction',
            
            events: {
                'click .downloadReport': 'downloadReport',
                'click .fa-download': '_downloadChart',
                'change .user_option':'project_action_change_all_filter',
                'change .partner_option':'project_action_change_all_filter',
                'change .project_option':'project_action_change_all_filter',
                'change .projectdate_based_filter' : 'on_change_project_date_based_filter',
                'click .apply_projectdashboard_date_filter': '_onApplyDateFilterProject',
                'click .clear_projectdashboard_date_filter': '_onClearProjectDateValues',
                'click .navigate_action_total_task': 'action_total_task',
                'click .navigate_action_total_project': 'action_total_project',
                'click .view_view_total_task_lst': 'view_total_task_list',
                'click .view_activity_lst': 'view_activity_list',
                'click #prev_buttons': 'prevPages',
                'click #next_buttons': 'nextPages',
                'click #prev_button': 'prevPage',
                'click #next_button': 'nextPage',
			},
            init: function (parent, context) {
                this._super.apply(this, arguments);
                this.state = {
                    rowsPerPage: 5,
                    currentempPage:1,totalallrows: 0,TaskList: [],
                    currentPage: 1,totalRows: 0,ActivityList: [],
                };
            },
            downloadReport: function (e) {
                var opt = {
                    margin: 1,
                    filename: 'ProjectDashboard.pdf',
                    image: { type: 'jpeg', quality: 0.98 },
                    html2canvas: { scale: 2 },
                    jsPDF: { unit: 'px', format: [1920, 1080], orientation: 'landscape' }
                };
                html2pdf().set(opt).from(document.getElementById("dashboard")).save()
            },

            _downloadChart(e) {
                var chartId = e.target.id.slice(0, e.target.id.length - 4)
                var chartEle = document.querySelector("#" + chartId)
                //     const chart = e.target.offsetParent.children[1].children[0]; // Get the chart canvas element
                const imageDataURL = chartEle.toDataURL('image/png'); // Generate image data URL
                const filename = chartId + '.png'; // Set your preferred filename
                const link = document.createElement('a');
                link.href = imageDataURL;
                link.download = filename;
                link.click();},
            
            start: function () {
                var self = this;
                this._super.apply(this, arguments);
                this.project_init_filters();
                this.load_all_projecttemplate_data();
                this.init_task_deadline_chart();
                this.init_task_stages_chart();
                this.init_task_projects_chart();
                this.init_timesheet_hours_chart();
                this.init_task_priority_chart();
                this.renderProjectTable();
            },
            
            getContext: function () {
                var context = {
                    DateFilterStartDate: this.DateFilterStartDate,
                    DateFilterEndDate: this.DateFilterEndDate,
                }
                return Object.assign(context)
            },

            // =============Filters================
            project_init_filters: function(){
                function getGreetings() {
                    var self = this;
                    var  greeting;
                    const now = new Date();
                    const hours = now.getHours();
                    if (hours >= 5 && hours < 12) {
                        greeting = "Good Morning";
                    }
                    else if (hours >= 12 && hours < 18) {
                        greeting = "Good Afternoon";
                    }
                    else {
                        greeting= "Good Evening";
                    }
                    return greeting;
                }
                var self = this;
                var params = {
                    model: 'project.task',
                    method: 'load_project_filters',
                    args: [],
                }
                rpc.query(params, {async: false})
                .then(function(result){
                    var filters = QWeb.render('ProjectFilter', {
                        
                        'users':result.users,
                        'partners':result.partners,
                        'projects':result.projects,
						'getGreeting':getGreetings(),
                        'user_name':result.user_name,
                        'user_img':result.user_img,
                        'widget':self,
                    });
                    self.users = result
                    self.partners = result
                    self.projects = result
                    $('.project_filter_header').html(filters);
                });
            },
            
            load_all_projectsfilters: function(){
                var self = this;
                var args = [];
                var vals = {};
                var custom_range = $('.date_input_fields').val();
                
                var user_id = $('.user_option').val();
                if(Number(user_id)>0){
                vals['user_id']=user_id;
                }
				var partner_id = $('.partner_option').val();
                if(Number(partner_id)>0){
                vals['partner_id']=partner_id;
                }
                var project_id = $('.project_option').val();
                if(Number(project_id)>0){
                vals['project_id']=project_id;
                }
				var date_opt = $('.projectdate_based_filter').val();
                if(date_opt && date_opt != 'custom_range'){
                    vals['date_opt'] = date_opt;
                }
                else(date_opt == 'custom_range')
                {
                vals['start_date'] = self.DateFilterStartDate;
                vals['end_date']=self.DateFilterEndDate;
                }

                var params = {
                    model: 'project.task',
                    method: 'load_project_data',
                    args: [vals],
                    context: self.getContext(),
                }
    
                rpc.query(params, {async: false})
                .then(function(result){
                    self.server_response = result;
                    if(result){
                        if(result.journals && result.journals.length){
                            self.journals = result.journals
                        }
                        var boxes = QWeb.render('ProjectCounter', {
                            'response':result,
                            'widget':self,
                        });
                    }
                });
            },

            _onApplyDateFilterProject: function (e) {
                var self = this;
                var start_date = self.StartDatePickerWidget.getValue();
                var end_date = self.EndDatePickerWidget.getValue();
                if (start_date === "Invalid date") {
                    alert("Invalid Start Date!.")
                } else if (end_date === "Invalid date") {
                    alert("Invalid End Date!.")
                } else {
                    if (start_date && end_date) {
    
                        if (start_date <= end_date) {
    
                            self.DateFilterStartDate = start_date;
                            self.DateFilterEndDate = end_date;
                            self.load_all_projecttemplate_data();
							self.load_all_projectsfilters();
                            self.init_task_deadline_chart();
                            self.init_task_stages_chart();
                            self.init_task_projects_chart();
                            self.init_timesheet_hours_chart();
                            self.init_task_priority_chart();
                            self.renderProjectTable();
                        } else {
                            alert(_t("Start date should be less than end date"));
                        }
                    } else {
                        alert(_t("Please enter start date and end date"));
                    }
                }
            },

            on_change_project_date_based_filter: function(event){
               
                var self = this;
                var value = $(event.currentTarget).val();
                if(value == 'custom_range'){
                    if (!self.StartDatePickerWidget){
                        this.StartDatePickerWidget = new (datepicker.DateWidget)(this);
                    }
                    if (!self.EndDatePickerWidget){
                        this.EndDatePickerWidget = new (datepicker.DateWidget)(this);
                    }
                    if(self.StartDatePickerWidget){
                        self.StartDatePickerWidget.appendTo($(".date_input_fields")).then((function () {
                            self.StartDatePickerWidget.$el.addClass("btn_middle_child o_input");
                            self.StartDatePickerWidget.$el.find("input").attr("placeholder", "Start Date");
                            self.StartDatePickerWidget.on("datetime_changed", self, function () {
                                $(".apply_projectdashboard_date_filter").removeClass("d-none");
                                $(".clear_projectdashboard_date_filter").removeClass("d-none");
                            });
                        }).bind(self));
                    }
                    if(self.EndDatePickerWidget){
                        self.EndDatePickerWidget.appendTo($(".date_input_fields")).then((function () {
                            self.EndDatePickerWidget.$el.addClass("btn_middle_child o_input");
                            self.EndDatePickerWidget.$el.find("input").attr("placeholder", "End Date");
                            self.EndDatePickerWidget.on("datetime_changed", self, function () {
                                $(".apply_projectdashboard_date_filter").removeClass("d-none");
                                $(".clear_projectdashboard_date_filter").removeClass("d-none");
                            });
                        }).bind(self));
                    }
                    self.project_show_date_range_block();
                } 
                else {
                    this.project_hide_date_range_block();
                    this.load_all_projecttemplate_data();
                    this.init_task_deadline_chart();
                    this.init_task_stages_chart();
                    this.init_task_projects_chart();
                    this.init_timesheet_hours_chart();
                    this.init_task_priority_chart();
                    this.renderProjectTable();
                }
            },
            project_show_date_range_block: function(){
                $('.date_input_fields').show();
                $('.apply_projectdashboard_date_filter').removeClass('d-none');
                $('.clear_projectdashboard_date_filter').removeClass('d-none');
            },
            project_hide_date_range_block: function(){
                $('.date_input_fields').attr("style", "display: none !important");
                $('.apply_projectdashboard_date_filter').addClass('d-none');
                $('.clear_projectdashboard_date_filter').addClass('d-none');
            },
            _onClearProjectDateValues: function () {
                this.DateFilterStartDate = false;
                this.DateFilterEndDate = false;
                this.load_all_projecttemplate_data();
                this.init_task_deadline_chart();
                this.init_task_stages_chart();
                this.init_task_projects_chart();
                this.init_timesheet_hours_chart();
                this.init_task_priority_chart();
                this.renderProjectTable();
                this.StartDatePickerWidget.setValue(false);
                this.EndDatePickerWidget.setValue(false);
            },
    
            project_action_change_all_filter: function(ev){
                this.load_all_projecttemplate_data();
                this.init_task_deadline_chart();
                this.init_task_stages_chart();
                this.init_task_projects_chart();
                this.init_timesheet_hours_chart();
                this.init_task_priority_chart();
                this.renderProjectTable();
    
            },


            // ================Render all template===========
            load_all_projecttemplate_data: function(){
                var self = this;
                var args = [];
                var vals = {};
                
                
                var user_id = $('.user_option').val();
                if(Number(user_id)>0){
                vals['user_id']=user_id;
                }
				var partner_id = $('.partner_option').val();
                if(Number(partner_id)>0){
                vals['partner_id']=partner_id;
                }
                var project_id = $('.project_option').val();
                if(Number(project_id)>0){
                vals['project_id']=project_id;
                }
				var date_opt = $('.projectdate_based_filter').val();
                if(date_opt && date_opt != 'custom_range'){
                    vals['date_opt'] = date_opt;
                }
                else(date_opt == 'custom_range')
                {
                vals['start_date'] = self.DateFilterStartDate;
                vals['end_date']=self.DateFilterEndDate;
                }

                var params = {
                    model: 'project.task',
                    method: 'load_project_data',
                    args: [vals],
                    context: self.getContext(),
                }
                              
                rpc.query(params, {async: false})
                .then(function(result){
                    self.server_response = result;
                    if(result){
                        if(result.journals && result.journals.length){
                            self.journals = result.journals
                        }
                    
                        var boxes = QWeb.render('ProjectCounter', {
                            'response':result,
                            'widget':self,
                        });
                        $('.project_count_boxes').html(boxes);
                        
                        self.state.TaskList = result.new_task_list || [];  
                        self.state.totalallrows = self.state.TaskList.length;
                        
                        var deadline_chart = QWeb.render('DeadlineChart', {
                            'widget':self,
                            'TaskList': self.state.TaskList,
                        });
                        $('.deadline_chart_container').html(deadline_chart);

                        var stages_chart = QWeb.render('StagesChart', {
                            'widget':self,
                        });
                        $('.stages_chart_container').html(stages_chart);

                        var timesheet_chart = QWeb.render('TimesheetChart', {
                            'widget':self,
                        });
                        $('.timesheet_chart_container').html(timesheet_chart);
                                               
                        self.state.ActivityList = result.activity_task_list || [];  
                        self.state.totalRows = self.state.ActivityList.length;  
                        
                        self.renderProjectTable();
                    }
                });
            },

            


            // ====================Counters==============
            action_total_task: function(ev){
                var self = this;
                var action = $(ev.currentTarget)[0] ? $(ev.currentTarget)[0].id : false;
                var domain = false;
                if(!action){
                    return
                }
                var title_name = ' ';
                if(action == 'total_task_data'){
                    domain = [['id','in',self.server_response.total_task_data]];
                    title_name = 'My Tasks'
                }else if (action == 'active_task_data') {
                    domain = [['id','in',self.server_response.active_task_data]];
                    title_name = 'Active Task'
                }else if (action == 'myoverdue_task_data') {
                    domain = [['id','in',self.server_response.myoverdue_task_data]];
                    title_name = 'MyOverdue Task'
                }else if (action == 'overdue_task_data') {
                    domain = [['id','in',self.server_response.overdue_task_data]];
                    title_name = 'Overdue Task'
                }else if (action == 'today_task_data') {
                    domain = [['id','in',self.server_response.today_task_data]];
                    title_name = 'Today Task'
                }else if (rec_id != 'undefined') {
                    domain = [["id", "=", rec_id]]
                }
                self.do_action({
                    name: _t(title_name),
                    type: 'ir.actions.act_window',
                    view_mode: 'list',
                    res_model: 'project.task',
                    domain: domain ,
                    context: {
                        search_default_no_share: true,
                    },
                    views: [[false, 'list'],[false, 'form']],
                });
            },
            
            action_total_project: function(ev){
                var self = this;
                var action = $(ev.currentTarget)[0] ? $(ev.currentTarget)[0].id : false;
                var domain = false;
                if(!action){
                    return
                }
                var title_name = ' ';
                if(action == 'total_project_data'){
                    domain = [['id','in',self.server_response.total_project_data]];
                    title_name = 'My Tasks'
                }else if (rec_id != 'undefined') {
                    domain = [["id", "=", rec_id]]
                }
                self.do_action({
                    name: _t(title_name),
                    type: 'ir.actions.act_window',
                    view_mode: 'list',
                    res_model: 'project.project',
                    domain: domain ,
                    context: {
                        search_default_no_share: true,
                    },
                    views: [[false, 'list'],[false, 'form']],
                });
            },

            // ============11 task deadline Chart 11===============
            init_task_deadline_chart: function(){
                var self = this;
                var vals = {};
                
                var user_id = $('.user_option').val();
                var partner_id = $('.partner_option').val();
                var project_id = $('.project_option').val();
                var date_opt = $('.projectdate_based_filter').val();
                
                if(Number(user_id)>0){
                vals['user_id']=user_id;
                }
                if(Number(partner_id)>0){
                vals['partner_id']=partner_id;
                }
                if(Number(project_id)>0){
                vals['project_id']=project_id;
                }
                if(date_opt && date_opt != 'custom_range'){
                    vals['date_opt'] = date_opt;
                }
                else(date_opt == 'custom_range')
                {
                vals['start_date'] = self.DateFilterStartDate;
                vals['end_date']=self.DateFilterEndDate;
                }

                var params = {
                    model: 'project.task',
                    method: 'load_project_data',
                    args: [vals],
                }
                
                rpc.query(params, {async: true})
                .then(function(result) {
                    var ctx = $("#task_deadline_chart_data");
                    new Chart(ctx, {
                        type: 'pie',
                        data: result.task_deadline_chart_data,
                        options: {
                            maintainAspectRatio: false,
                            onClick: (evt, elements) => {
                            if (elements.length > 0) {
                                const element = elements[0];
                                const clickedIndex = element.index;
                                const clickedLabel = result.task_deadline_chart_data.labels[clickedIndex];
                                const clickedValue = result.task_deadline_chart_data.datasets[0].detail[clickedIndex]
                                var options = {
                                };
                                self.do_action({
                                    name: _t(clickedLabel),
                                    type: 'ir.actions.act_window',
                                    res_model: 'project.task',
                                    domain: [["id", "in", clickedValue]],
                                    view_mode: 'list,form',
                                    views: [
                                        [false, 'list'],
                                        [false, 'form']
                                    ],
                                    target: 'current'
                                }, options)
                            } else {
                                console.log("Click outside chart area");
                            }
                        }
    
                        }
                    });
                });
            },

            // ============22 task stages Chart 22===============
            init_task_stages_chart: function(){
                var self = this;
                var vals = {};
                
                var user_id = $('.user_option').val();
                var partner_id = $('.partner_option').val();
                var project_id = $('.project_option').val();
                var date_opt = $('.projectdate_based_filter').val();
                
                if(Number(user_id)>0){
                vals['user_id']=user_id;
                }
                if(Number(partner_id)>0){
                vals['partner_id']=partner_id;
                }
                if(Number(project_id)>0){
                vals['project_id']=project_id;
                }
                if(date_opt && date_opt != 'custom_range'){
                    vals['date_opt'] = date_opt;
                }
                else(date_opt == 'custom_range')
                {
                vals['start_date'] = self.DateFilterStartDate;
                vals['end_date']=self.DateFilterEndDate;
                }

                var params = {
                    model: 'project.task',
                    method: 'load_project_data',
                    args: [vals],
                }
                
                rpc.query(params, {async: true})
                .then(function(result) {
                    var ctx = $("#stages_chart_data");
                    new Chart(ctx, {
                        type: 'doughnut',
                        data: result.stages_chart_data,
                        options: {
                            maintainAspectRatio: false,
                            onClick: (evt, elements) => {
                            if (elements.length > 0) {
                                const element = elements[0];
                                const clickedIndex = element.index;
                                const clickedLabel = result.stages_chart_data.labels[clickedIndex];
                                const clickedValue = result.stages_chart_data.datasets[0].detail[clickedIndex]
                                var options = {
                                };
                                self.do_action({
                                    name: _t(clickedLabel),
                                    type: 'ir.actions.act_window',
                                    res_model: 'project.task',
                                    domain: [["id", "in", clickedValue]],
                                    view_mode: 'list,form',
                                    views: [
                                        [false, 'list'],
                                        [false, 'form']
                                    ],
                                    target: 'current'
                                }, options)
                            } else {
                                console.log("Click outside chart area");
                            }
                        }
    
                        }
                    });
                });
            },

            // ============33 task projects Chart 33===============
            init_task_projects_chart: function(){
                var self = this;
                var vals = {};
                
                var user_id = $('.user_option').val();
                var partner_id = $('.partner_option').val();
                var project_id = $('.project_option').val();
                var date_opt = $('.projectdate_based_filter').val();
                
                if(Number(user_id)>0){
                vals['user_id']=user_id;
                }
                if(Number(partner_id)>0){
                vals['partner_id']=partner_id;
                }
                if(Number(project_id)>0){
                vals['project_id']=project_id;
                }
                if(date_opt && date_opt != 'custom_range'){
                    vals['date_opt'] = date_opt;
                }
                else(date_opt == 'custom_range')
                {
                vals['start_date'] = self.DateFilterStartDate;
                vals['end_date']=self.DateFilterEndDate;
                }

                var params = {
                    model: 'project.task',
                    method: 'load_project_data',
                    args: [vals],
                }
                
                rpc.query(params, {async: true})
                .then(function(result) {
                    var ctx = $("#project_chart_data");
                    new Chart(ctx, {
                        type: 'bar',
                        data: result.project_chart_data,
                        options: {
                            maintainAspectRatio: false,
                            onClick: (evt, elements) => {
                            if (elements.length > 0) {
                                const element = elements[0];
                                const clickedIndex = element.index;
                                const clickedLabel = result.project_chart_data.labels[clickedIndex];
                                const clickedValue = result.project_chart_data.datasets[0].detail[clickedIndex]
                                var options = {
                                };
                                self.do_action({
                                    name: _t(clickedLabel),
                                    type: 'ir.actions.act_window',
                                    res_model: 'project.task',
                                    domain: [["id", "in", clickedValue]],
                                    view_mode: 'list,form',
                                    views: [
                                        [false, 'list'],
                                        [false, 'form']
                                    ],
                                    target: 'current'
                                }, options)
                            } else {
                                console.log("Click outside chart area");
                            }
                        }
    
                        }
                    });
                });
            },

            // ============44 timesheet hours Chart 44===============
            init_timesheet_hours_chart: function(){
                var self = this;
                var vals = {};
                
                var user_id = $('.user_option').val();
                var partner_id = $('.partner_option').val();
                var project_id = $('.project_option').val();
                var date_opt = $('.projectdate_based_filter').val();
                
                if(Number(user_id)>0){
                vals['user_id']=user_id;
                }
                if(Number(partner_id)>0){
                vals['partner_id']=partner_id;
                }
                if(Number(project_id)>0){
                vals['project_id']=project_id;
                }
                if(date_opt && date_opt != 'custom_range'){
                    vals['date_opt'] = date_opt;
                }
                else(date_opt == 'custom_range')
                {
                vals['start_date'] = self.DateFilterStartDate;
                vals['end_date']=self.DateFilterEndDate;
                }

                var params = {
                    model: 'project.task',
                    method: 'load_project_data',
                    args: [vals],
                }
                
                rpc.query(params, {async: true})
                .then(function(result) {
                    var ctx = $("#timesheet_chart_data");
                    new Chart(ctx, {
                        type: 'line',
                        data: result.timesheet_chart_data,
                        options: {
                            maintainAspectRatio: false,
                            scales: {
                                y: {
                                    beginAtZero: true,
                                    // title: {
                                    //     display: true,
                                    //     text: 'Hours'
                                    // },
                                    ticks: {
                                        callback: function(value, index, values) {
                                            return value + ' hrs';
                                        }
                                    }
                                }
                            },
                            onClick: (evt, elements) => {
                                if (elements.length > 0) {
                                    const element = elements[0];
                                    const clickedIndex = element.index;
                                    const clickedValue = result.timesheet_chart_data.datasets[0].detail[clickedIndex]; // Timesheet IDs
                                    var options = {};
                                    self.do_action({
                                        name: _t('Timesheet Entries'), // Customize the action name
                                        type: 'ir.actions.act_window',
                                        res_model: 'account.analytic.line', // Use the correct model
                                        domain: [["id", "in", clickedValue]],
                                        view_mode: 'list,form',
                                        views: [
                                            [false, 'list'],
                                            [false, 'form']
                                        ],
                                        target: 'current'
                                    }, options);
                                } else {
                                    // Handle click if no data point is clicked
                                }
                            }
    
                        }
                    });
                });
            },

            // ============55 task priority Chart 55===============
            init_task_priority_chart: function(){
                var self = this;
                var vals = {};
                
                var user_id = $('.user_option').val();
                var partner_id = $('.partner_option').val();
                var project_id = $('.project_option').val();
                var date_opt = $('.projectdate_based_filter').val();
                
                if(Number(user_id)>0){
                vals['user_id']=user_id;
                }
                if(Number(partner_id)>0){
                vals['partner_id']=partner_id;
                }
                if(Number(project_id)>0){
                vals['project_id']=project_id;
                }
                if(date_opt && date_opt != 'custom_range'){
                    vals['date_opt'] = date_opt;
                }
                else(date_opt == 'custom_range')
                {
                vals['start_date'] = self.DateFilterStartDate;
                vals['end_date']=self.DateFilterEndDate;
                }

                var params = {
                    model: 'project.task',
                    method: 'load_project_data',
                    args: [vals],
                }
                
                rpc.query(params, {async: true})
                .then(function(result) {
                    var ctx = $("#task_priority_chart_data");
                    new Chart(ctx, {
                        type: 'bar',
                        data: result.task_priority_chart_data,
                        options: {
                            maintainAspectRatio: false,
                            onClick: (evt, elements) => {
                            if (elements.length > 0) {
                                const element = elements[0];
                                const clickedIndex = element.index;
                                const clickedLabel = result.task_priority_chart_data.labels[clickedIndex];
                                const clickedValue = result.task_priority_chart_data.datasets[0].detail[clickedIndex]
                                var options = {
                                };
                                self.do_action({
                                    name: _t(clickedLabel),
                                    type: 'ir.actions.act_window',
                                    res_model: 'project.task',
                                    domain: [["id", "in", clickedValue]],
                                    view_mode: 'list,form',
                                    views: [
                                        [false, 'list'],
                                        [false, 'form']
                                    ],
                                    target: 'current'
                                }, options)
                            } else {
                                console.log("Click outside chart area");
                            }
                        }
    
                        }
                    });
                });
            },

            // ==============List================
            renderProjectTable: function () {
                console.log("--this.state.totalallrows", this.state.totalallrows);
                
                var project_table = QWeb.render('ProjectTable', {
                    'widget': this,
                    // 'TaskList': this.state.TaskList,
                    'ActivityList': this.state.ActivityList,  // Pass expProductList to template
                });
                $('.project_table_container').html(project_table);
                this.renderTotalTaskPrTbl();
                this.renderactivityTbl(); 
            },

            // ======11 total task list 11========
            
            renderTotalTaskPrTbl: function () {
                var sstart = (this.state.currentempPage - 1) * this.state.rowsPerPage;
                var eend = sstart + this.state.rowsPerPage;
                var ppaginatedData = this.state.TaskList.slice(sstart, eend);
            
                var tbody = $("#myTable_all_task tbody");
                tbody.empty();
            
                ppaginatedData.forEach(function (row) {
                    var tr = $("<tr>").attr('data-record-id', row.id);
                    $("<td>").text(row.name || '-').appendTo(tr);
                    $("<td>").text(row.project_id[1] || '-').appendTo(tr);
            
                    // Format Deadline Date
                    var deadlineDate = row.date_deadline ? new Date(row.date_deadline) : null;
                    var today = new Date();
                    today.setHours(0, 0, 0, 0); // Reset time to midnight for accurate comparison
            
                    
                    var dateDisplay = '-';
                    var bgColor = ''; // Initialize background color

                    if (deadlineDate) {
                        var timeDiff = deadlineDate - today;
                        var daysDiff = Math.round(timeDiff / (1000 * 60 * 60 * 24));

                        if (daysDiff === 0) {
                            dateDisplay = 'Today';
                            bgColor = '#ffea80';
                        } else if (daysDiff < 0) {
                            dateDisplay = Math.abs(daysDiff) + ' days ago';
                            bgColor = '#ff8a63';
                        } else {
                            dateDisplay = daysDiff + ' days';
                            bgColor = '#8aad84';
                        }
                    }

                    // Create a span element and apply background color and styles
                    var dateSpan = $("<span>").html(dateDisplay)
                        .css({
                            'background-color': bgColor,
                            'border-radius': '5px',
                            'white-space': 'nowrap', // Prevent text wrapping
                            'min-width': '120px', // Set a minimum width (adjust as needed)
                            'min-height': '23px',
                            'display': 'inline-block', // Important for min-width to work
                            'text-align': 'center' // Center text within the span
                        });

                    // Append the span to the table cell
                    $("<td>").append(dateSpan)
                        .css({
                            'text-align': 'center' // Center the span within the cell
                        })
                        .appendTo(tr);
                    
            
                    // Display Priority as Flag
                    var priorityDisplay = '-';
                    if (row.priority) {
                        var flagColor = row.priority.toLowerCase() === '0' ? 'green' : 'red';
                        var priorityText = row.priority.toLowerCase() === '0' ? 'Low Priority' : 'High Priority';
                        priorityDisplay = '<center><i class="fa fa-flag-o" style="color: ' + flagColor + ';" title="' + priorityText + '"></i></center>'; 
                    }
                    $("<td>").html(priorityDisplay).appendTo(tr);
            
                    // View buttons
                    var viewButton = $("<button>")
                        .addClass("btn btn-primary view_view_total_task_lst")
                        .attr("data-rec-id", row.id)
                        .text("View");
                    $("<td>").append(viewButton).appendTo(tr);
            
                    tbody.append(tr);
                }, this);
            },
            
            prevPages: function () {
                var c_page = document.getElementById('tsk_list');
                c_page.textContent = this.state.currentempPage - 1;
                if (this.state.currentempPage > 1) {
                    this.state.currentempPage--;
                    this.renderTotalTaskPrTbl();
                    document.getElementById("next_buttons").disabled = false;
                }
                if (this.state.currentempPage === 1) {
                    document.getElementById("prev_buttons").disabled = true;
                } else {
                    document.getElementById("prev_buttons").disabled = false;
                }
            },
            
            nextPages: function () {
                var c_page = document.getElementById('tsk_list');
                c_page.textContent = this.state.currentempPage + 1;
                if ((this.state.currentempPage * this.state.rowsPerPage) < this.state.totalallrows) {
                    this.state.currentempPage++;
                    this.renderTotalTaskPrTbl();
                    document.getElementById("prev_buttons").disabled = false;
                }
                if (Math.ceil(this.state.totalallrows / this.state.rowsPerPage) === this.state.currentempPage) {
                    document.getElementById("next_buttons").disabled = true;
                } else {
                    document.getElementById("next_buttons").disabled = false;
                }
            },
            
            view_total_task_list: function (ev) {
                var recId = $(ev.currentTarget).attr('data-rec-id');
                this.do_action({
                    type: 'ir.actions.act_window',
                    res_model: 'project.task',
                    res_id: parseInt(recId, 10),
                    views: [[false, 'form']],
                    target: 'current'
                });
            },

            // =====22 activity list 22=======
            renderactivityTbl: function () {
                var sstart = (this.state.currentPage - 1) * this.state.rowsPerPage;
                var eend = sstart + this.state.rowsPerPage;
                var ppaginatedData = this.state.ActivityList.slice(sstart, eend);
            
                var tbody = $("#myTable_activity tbody");
                tbody.empty();
            
                ppaginatedData.forEach(function (row) {
                    var tr = $("<tr>").attr('data-record-id', row.id);
                    $("<td>").text(row.res_name || '-').appendTo(tr);
                    $("<td>").text(row.activity_type_id[1] || '-').appendTo(tr);
                    $("<td>").text(row.summary || '-').appendTo(tr);
                    $("<td>").text(row.date_deadline || '-').appendTo(tr);
            
                    // View buttons
                    var viewButton = $("<button>")
                        .addClass("btn btn-primary view_activity_lst")
                        .attr("data-rec-id", row.id)
                        .text("View");
                    $("<td>").append(viewButton).appendTo(tr);
            
                    tbody.append(tr);
                }, this);
            },
            
            prevPage: function () {
                var c_page = document.getElementById('activity_list')
                    c_page.textContent = this.state.currentPage - 1
                    if (this.state.currentPage > 1) {
                        this.state.currentPage--;

                        this.renderactivityTbl();
                        document.getElementById("next_button").disabled = false;
                    }
                    if (this.state.currentPage == 1) {
                        document.getElementById("prev_button").disabled = true;
                    } else {
                        document.getElementById("prev_button").disabled = false;
                    }
            },

            nextPage: function () {
                var c_page = document.getElementById('activity_list')
                    c_page.textContent = this.state.currentPage + 1
                    if ((this.state.currentPage * this.state.rowsPerPage) < this.state.totalRows) {
                        this.state.currentPage++;
                        this.renderactivityTbl();
                        document.getElementById("prev_button").disabled = false;
                    }
                    if (Math.ceil(this.state.totalRows / this.state.rowsPerPage) == this.state.currentPage) {
                        document.getElementById("next_button").disabled = true;
                    } else {
                        document.getElementById("next_button").disabled = false;
                    }
            },

            view_activity_list: function (ev) {
                var recId = $(ev.currentTarget).attr('data-rec-id');
                this.do_action({
                    type: 'ir.actions.act_window',
                    res_model: 'mail.activity',
                    res_id: parseInt(recId, 10),
                    views: [[false, 'form']],
                    target: 'current'
                });
            },

        });
        
        core.action_registry.add('open_project_dashboard', ProjectDashboard);
    
        return {
            ProjectDashboard: ProjectDashboard,
        };
    });
