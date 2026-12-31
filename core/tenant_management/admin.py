from django.contrib import admin
from django.utils.html import format_html
from .models import Plan, TenantModel, Subscription, UsageRecord, User, TenantConfigurationModel
from core.channel_integration.models import Channel
from .application.services import TenantApplicationService
from .infrastructure.repositories import DjangoTenantRepository
from .utils import get_api_key_display_info, obfuscate_ai_settings
import json

@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'max_daily_interactions', 'max_monthly_interactions', 'price')
    search_fields = ('name',)

@admin.register(TenantModel)
class TenantAdmin(admin.ModelAdmin):
    list_display = ('name', 'status', 'created_at')
    search_fields = ('name',)
    list_filter = ('status',)

@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('tenant', 'plan', 'google_email', 'start_date', 'end_date', 'status')
    search_fields = ('tenant__name', 'plan__name')
    list_filter = ('status', 'plan')
    autocomplete_fields = ('tenant', 'plan')
    readonly_fields = ('google_email',)

    def google_email(self, obj):
        # Find the channel of type 'EMAIL' for the tenant and get the email from configuration
        channel = Channel.objects.filter(tenant_id=obj.tenant.id, channel_type='EMAIL').first()
        if channel and 'email' in channel.configuration:
            return channel.configuration['email']
        return "N/A"
    google_email.short_description = 'Google Email'

    def save_model(self, request, obj: Subscription, form, change):
        """
        Override save_model to use the application service for plan changes.
        """
        # Check if the plan has actually changed
        if 'plan' in form.changed_data:
            try:
                # Instantiate the service
                tenant_repo = DjangoTenantRepository()
                service = TenantApplicationService(tenant_repo)
                
                # Use the service to change the plan, which will publish the event
                new_plan_name = obj.plan.name
                service.change_tenant_plan(obj.tenant.id, new_plan_name)
                
                # The service already saves the tenant, but we might need to save other
                # subscription fields that are not handled by the service.
                # Let's call the original save for other fields.
                obj.save()

            except Exception as e:
                # Log the error and show a message to the admin user
                self.message_user(request, f"An error occurred: {e}", level='error')
                return
        else:
            # If the plan hasn't changed, use the default save behavior
            super().save_model(request, obj, form, change)

@admin.register(UsageRecord)
class UsageRecordAdmin(admin.ModelAdmin):
    list_display = ('tenant', 'timestamp', 'interaction_count')
    search_fields = ('tenant__name',)
    list_filter = ('timestamp',)
    autocomplete_fields = ('tenant',)

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('email', 'tenant', 'is_staff', 'is_active')
    search_fields = ('email', 'tenant__name')
    list_filter = ('is_staff', 'is_active', 'groups')
    autocomplete_fields = ('tenant',)

@admin.register(TenantConfigurationModel)
class TenantConfigurationAdmin(admin.ModelAdmin):
    list_display = ('tenant', 'ai_provider', 'api_key_status', 'channels_count', 'current_plan')
    search_fields = ('tenant__name',)
    autocomplete_fields = ('tenant',)
    readonly_fields = ('ai_settings_display', 'api_key_info', 'current_plan_info')

    def ai_provider(self, obj):
        """Display the AI provider from settings"""
        if obj.ai_settings and 'provider' in obj.ai_settings:
            return obj.ai_settings['provider'].upper()
        return "Not configured"
    ai_provider.short_description = 'AI Provider'

    def api_key_status(self, obj):
        """Display API key status with color coding"""
        if not obj.ai_settings or 'api_key' not in obj.ai_settings:
            return format_html('<span style="color: red;">❌ No API Key</span>')

        api_key = obj.ai_settings.get('api_key', '')
        if not api_key:
            return format_html('<span style="color: red;">❌ No API Key</span>')

        return format_html('<span style="color: green;">✅ Configured</span>')
    api_key_status.short_description = 'API Key Status'

    def channels_count(self, obj):
        """Display number of configured channels"""
        if obj.channel_settings:
            return len(obj.channel_settings)
        return 0
    channels_count.short_description = 'Channels'

    def ai_settings_display(self, obj):
        """Display AI settings with obfuscated API key"""
        if not obj.ai_settings:
            return "No AI settings configured"

        obfuscated_settings = obfuscate_ai_settings(obj.ai_settings)
        return format_html('<pre>{}</pre>', json.dumps(obfuscated_settings, indent=2))
    ai_settings_display.short_description = 'AI Settings (Secure View)'

    def api_key_info(self, obj):
        """Display API key information securely"""
        if not obj.ai_settings:
            return "No AI settings configured"

        return get_api_key_display_info(obj.ai_settings)
    api_key_info.short_description = 'API Key Info'

    def current_plan(self, obj):
        """Display current plan with status"""
        try:
            subscription = obj.tenant.subscription
            if subscription.status == 'active':
                return format_html('<span style="color: green;">✅ {}</span>', subscription.plan.name)
            else:
                return format_html('<span style="color: orange;">⚠️ {} ({})</span>',
                                   subscription.plan.name, subscription.status)
        except Subscription.DoesNotExist:
            return format_html('<span style="color: red;">❌ No Plan</span>')
    current_plan.short_description = 'Current Plan'

    def current_plan_info(self, obj):
        """Display detailed plan information"""
        try:
            subscription = obj.tenant.subscription
            plan = subscription.plan
            return format_html(
                '<strong>Plan:</strong> {}<br>'
                '<strong>Status:</strong> {}<br>'
                '<strong>Daily Limit:</strong> {}<br>'
                '<strong>Monthly Limit:</strong> {}<br>'
                '<strong>Price:</strong> ${}<br>'
                '<strong>Start Date:</strong> {}',
                plan.name,
                subscription.status,
                plan.max_daily_interactions,
                plan.max_monthly_interactions,
                plan.price,
                subscription.start_date.strftime('%Y-%m-%d %H:%M')
            )
        except Subscription.DoesNotExist:
            return "No subscription found for this tenant"
    current_plan_info.short_description = 'Plan Information'

    fieldsets = (
        ('Tenant Information', {
            'fields': ('tenant',)
        }),
        ('Subscription Management', {
            'fields': ('current_plan_info',),
            'description': 'Current plan information and plan management.'
        }),
        ('AI Configuration', {
            'fields': ('ai_settings_display', 'api_key_info'),
            'description': 'AI settings with sensitive information obfuscated for security.'
        }),
        ('Raw Data (Use with caution)', {
            'fields': ('ai_settings', 'channel_settings', 'routing_rules'),
            'classes': ('collapse',),
            'description': 'WARNING: Raw data may contain sensitive information. Only expand if necessary.'
        }),
    )

    def get_form(self, request, obj=None, **kwargs):
        """Customize the form to add plan selection"""
        # First exclude any fields that might cause issues
        if 'fields' in kwargs:
            # Remove plan_selector from fields if it exists
            if 'plan_selector' in kwargs['fields']:
                fields = list(kwargs['fields'])
                fields.remove('plan_selector')
                kwargs['fields'] = fields

        form = super().get_form(request, obj, **kwargs)

        # Add plan selector field only for existing objects
        if obj:
            from django import forms
            form.base_fields['plan_selector'] = forms.ModelChoiceField(
                queryset=Plan.objects.all(),
                required=False,
                help_text='Select a new plan to change the tenant subscription',
                label='Change Plan To'
            )

            # Set current plan as initial value
            try:
                current_plan = obj.tenant.subscription.plan
                form.base_fields['plan_selector'].initial = current_plan
            except Subscription.DoesNotExist:
                pass

        return form

    def get_fieldsets(self, request, obj=None):
        """Dynamically adjust fieldsets based on whether we're editing an existing object"""
        base_fieldsets = [
            ('Tenant Information', {
                'fields': ('tenant',)
            }),
            ('Subscription Management', {
                'fields': ('current_plan_info',),
                'description': 'Current plan information and plan management.'
            }),
            ('AI Configuration', {
                'fields': ('ai_settings_display', 'api_key_info'),
                'description': 'AI settings with sensitive information obfuscated for security.'
            }),
            ('Raw Data (Use with caution)', {
                'fields': ('ai_settings', 'channel_settings', 'routing_rules'),
                'classes': ('collapse',),
                'description': 'WARNING: Raw data may contain sensitive information. Only expand if necessary.'
            }),
        ]

        # Add plan selector to subscription management section if editing existing object
        if obj:
            # Modify the subscription management fieldset to include plan_selector
            for i, (name, options) in enumerate(base_fieldsets):
                if name == 'Subscription Management':
                    new_options = options.copy()
                    current_fields = list(new_options['fields'])
                    current_fields.append('plan_selector')
                    new_options['fields'] = tuple(current_fields)
                    base_fieldsets[i] = (name, new_options)
                    break

        return base_fieldsets

    def save_model(self, request, obj, form, change):
        """Override save to handle plan changes"""
        super().save_model(request, obj, form, change)

        # Check if plan was changed
        if 'plan_selector' in form.cleaned_data and form.cleaned_data['plan_selector']:
            new_plan = form.cleaned_data['plan_selector']

            try:
                subscription = obj.tenant.subscription
                if subscription.plan != new_plan:
                    # Use the application service to change the plan
                    tenant_repo = DjangoTenantRepository()
                    service = TenantApplicationService(tenant_repo)
                    service.change_tenant_plan(obj.tenant.id, new_plan.name)

                    self.message_user(
                        request,
                        f"Plan changed successfully from {subscription.plan.name} to {new_plan.name}",
                        level='success'
                    )
            except Subscription.DoesNotExist:
                # Create new subscription if none exists
                Subscription.objects.create(
                    tenant=obj.tenant,
                    plan=new_plan,
                    status='active'
                )
                self.message_user(
                    request,
                    f"New subscription created with plan {new_plan.name}",
                    level='success'
                )
            except Exception as e:
                self.message_user(
                    request,
                    f"Error changing plan: {e}",
                    level='error'
                )
