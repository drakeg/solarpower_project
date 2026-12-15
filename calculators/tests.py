from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .utilities import (
    calculate_daily_load,
    calculate_inverter_size,
    calculate_savings,
    calculate_system_size,
)


class SolarSavingsCalculatorTests(TestCase):
    def test_get_displays_calculator_form(self):
        response = self.client.get(reverse('calculators:solar_savings_calculator'))

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['savings_breakdown'])
        self.assertEqual(response.context['active_page'], 'calculators')

    def test_valid_post_calculates_savings(self):
        response = self.client.post(
            reverse('calculators:solar_savings_calculator'),
            {
                'current_energy_cost': '200.00',
                'solar_system_cost': '24000.00',
                'solar_system_lifetime': '20',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['savings_breakdown']['annual_utility_cost'], Decimal('2400.00'))
        self.assertEqual(response.context['savings_breakdown']['annualized_system_cost'], Decimal('1200.00'))
        self.assertEqual(response.context['savings_breakdown']['annual_net_savings'], Decimal('1200.00'))
        self.assertEqual(response.context['savings_breakdown']['lifetime_utility_cost'], Decimal('48000.00'))
        self.assertEqual(response.context['savings_breakdown']['lifetime_net_savings'], Decimal('24000.00'))

    def test_invalid_post_does_not_reference_unassigned_result(self):
        response = self.client.post(
            reverse('calculators:solar_savings_calculator'),
            {
                'current_energy_cost': '',
                'solar_system_cost': '24000.00',
                'solar_system_lifetime': '20',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['form'].is_valid())
        self.assertIsNone(response.context['savings_breakdown'])

    def test_negative_costs_and_zero_lifetime_are_rejected(self):
        response = self.client.post(
            reverse('calculators:solar_savings_calculator'),
            {
                'current_energy_cost': '-1.00',
                'solar_system_cost': '-24000.00',
                'solar_system_lifetime': '0',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['form'].is_valid())
        self.assertIsNone(response.context['savings_breakdown'])


class CalculateSavingsTests(TestCase):
    def test_calculate_savings_uses_decimal_inputs(self):
        result = calculate_savings(
            {
                'current_energy_cost': Decimal('200.00'),
                'solar_system_cost': Decimal('24000.00'),
                'solar_system_lifetime': 20,
            },
        )

        self.assertEqual(result['annual_utility_cost'], Decimal('2400.00'))
        self.assertEqual(result['annualized_system_cost'], Decimal('1200.00'))
        self.assertEqual(result['annual_net_savings'], Decimal('1200.00'))
        self.assertEqual(result['lifetime_utility_cost'], Decimal('48000.00'))
        self.assertEqual(result['lifetime_net_savings'], Decimal('24000.00'))


class SolarSystemSizingTests(TestCase):
    def test_get_displays_system_sizing_form(self):
        response = self.client.get(
            reverse('calculators:solar_system_sizing_calculator'),
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['sizing_result'])
        self.assertEqual(response.context['active_page'], 'calculators')

    def test_worksheet_handoff_prefills_daily_energy(self):
        response = self.client.get(
            reverse('calculators:solar_system_sizing_calculator'),
            {'daily_energy_use': '1240'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['form']['daily_energy_use'].value(), '1240')
        self.assertIsNone(response.context['sizing_result'])

    def test_valid_post_calculates_array_and_battery_requirements(self):
        response = self.client.post(
            reverse('calculators:solar_system_sizing_calculator'),
            {
                'daily_energy_use': '2400',
                'peak_sun_hours': '5',
                'system_efficiency': '80',
                'autonomy_days': '1',
                'battery_voltage': '12',
                'usable_battery_percent': '80',
            },
        )

        result = response.context['sizing_result']
        self.assertEqual(response.status_code, 200)
        self.assertEqual(result['required_array_watts'], Decimal('600'))
        self.assertEqual(result['required_usable_battery_wh'], Decimal('2400'))
        self.assertEqual(result['required_nominal_battery_wh'], Decimal('3000'))
        self.assertEqual(result['required_battery_ah'], Decimal('250'))

    def test_invalid_sizing_inputs_do_not_calculate(self):
        response = self.client.post(
            reverse('calculators:solar_system_sizing_calculator'),
            {
                'daily_energy_use': '0',
                'peak_sun_hours': '0',
                'system_efficiency': '0',
                'autonomy_days': '-1',
                'battery_voltage': '0',
                'usable_battery_percent': '0',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['form'].is_valid())
        self.assertIsNone(response.context['sizing_result'])


class CalculateSystemSizeTests(TestCase):
    def test_calculate_system_size_uses_efficiency_and_usable_capacity(self):
        result = calculate_system_size(
            {
                'daily_energy_use': Decimal('2400'),
                'peak_sun_hours': Decimal('5'),
                'system_efficiency': Decimal('80'),
                'autonomy_days': Decimal('1'),
                'battery_voltage': Decimal('12'),
                'usable_battery_percent': Decimal('80'),
            },
        )

        self.assertEqual(result['required_array_watts'], Decimal('600'))
        self.assertEqual(result['required_nominal_battery_wh'], Decimal('3000'))
        self.assertEqual(result['required_battery_ah'], Decimal('250'))


class LoadEstimatorTests(TestCase):
    def test_get_displays_load_estimator_form(self):
        response = self.client.get(reverse('calculators:load_estimator'))

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['load_result'])
        self.assertEqual(response.context['active_page'], 'calculators')

    def test_valid_post_calculates_daily_energy(self):
        response = self.client.post(
            reverse('calculators:load_estimator'),
            {
                'appliance_name': 'Laptop',
                'watts': '65',
                'quantity': '2',
                'hours_per_day': '8',
            },
        )

        result = response.context['load_result']
        self.assertEqual(response.status_code, 200)
        self.assertEqual(result['daily_wh'], Decimal('1040'))
        self.assertEqual(result['daily_kwh'], Decimal('1.04'))

    def test_invalid_load_inputs_do_not_calculate(self):
        response = self.client.post(
            reverse('calculators:load_estimator'),
            {
                'appliance_name': 'Invalid',
                'watts': '0',
                'quantity': '0',
                'hours_per_day': '25',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['form'].is_valid())
        self.assertIsNone(response.context['load_result'])


class CalculateDailyLoadTests(TestCase):
    def test_calculate_daily_load_accounts_for_quantity_and_runtime(self):
        result = calculate_daily_load(
            {
                'watts': Decimal('65'),
                'quantity': 2,
                'hours_per_day': Decimal('8'),
            },
        )

        self.assertEqual(result['daily_wh'], Decimal('1040'))
        self.assertEqual(result['daily_kwh'], Decimal('1.04'))


class LoadWorksheetTests(TestCase):
    def test_get_displays_multiple_load_rows(self):
        response = self.client.get(reverse('calculators:load_worksheet'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['formset'].forms), 5)
        self.assertIsNone(response.context['total_daily_wh'])

    def test_multiple_loads_are_totaled(self):
        response = self.client.post(
            reverse('calculators:load_worksheet'),
            {
                'form-TOTAL_FORMS': '2',
                'form-INITIAL_FORMS': '0',
                'form-MIN_NUM_FORMS': '0',
                'form-MAX_NUM_FORMS': '20',
                'form-0-appliance_name': 'Laptop',
                'form-0-watts': '65',
                'form-0-quantity': '2',
                'form-0-hours_per_day': '8',
                'form-1-appliance_name': 'Lights',
                'form-1-watts': '10',
                'form-1-quantity': '4',
                'form-1-hours_per_day': '5',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['formset'].is_valid())
        self.assertEqual(response.context['total_daily_wh'], Decimal('1240'))
        self.assertEqual(response.context['total_daily_kwh'], Decimal('1.24'))
        self.assertEqual(len(response.context['load_results']), 2)
        self.assertContains(response, 'daily_energy_use=1240')

    def test_blank_rows_are_ignored(self):
        response = self.client.post(
            reverse('calculators:load_worksheet'),
            {
                'form-TOTAL_FORMS': '2',
                'form-INITIAL_FORMS': '0',
                'form-MIN_NUM_FORMS': '0',
                'form-MAX_NUM_FORMS': '20',
                'form-0-appliance_name': 'Fan',
                'form-0-watts': '40',
                'form-0-quantity': '1',
                'form-0-hours_per_day': '6',
                'form-1-appliance_name': '',
                'form-1-watts': '',
                'form-1-quantity': '',
                'form-1-hours_per_day': '',
            },
        )

        self.assertTrue(response.context['formset'].is_valid())
        self.assertEqual(response.context['total_daily_wh'], Decimal('240'))
        self.assertEqual(len(response.context['load_results']), 1)
        self.assertContains(response, 'daily_energy_use=240')

    def test_partially_filled_row_is_rejected(self):
        response = self.client.post(
            reverse('calculators:load_worksheet'),
            {
                'form-TOTAL_FORMS': '1',
                'form-INITIAL_FORMS': '0',
                'form-MIN_NUM_FORMS': '0',
                'form-MAX_NUM_FORMS': '20',
                'form-0-appliance_name': 'Fan',
                'form-0-watts': '',
                'form-0-quantity': '',
                'form-0-hours_per_day': '',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['formset'].is_valid())
        self.assertIsNone(response.context['total_daily_wh'])

    def test_more_than_twenty_rows_are_rejected_without_calculating(self):
        data = {
            'form-TOTAL_FORMS': '21',
            'form-INITIAL_FORMS': '0',
            'form-MIN_NUM_FORMS': '0',
            'form-MAX_NUM_FORMS': '20',
        }
        for index in range(21):
            data.update({
                f'form-{index}-appliance_name': f'Load {index}',
                f'form-{index}-watts': '10',
                f'form-{index}-quantity': '1',
                f'form-{index}-hours_per_day': '1',
            })

        response = self.client.post(reverse('calculators:load_worksheet'), data)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['formset'].is_valid())
        self.assertEqual(len(response.context['formset'].forms), 20)
        self.assertIsNone(response.context['total_daily_wh'])
        self.assertEqual(response.context['load_results'], [])
        self.assertTrue(response.context['formset'].non_form_errors())

    def test_twenty_rows_remain_valid(self):
        data = {
            'form-TOTAL_FORMS': '20',
            'form-INITIAL_FORMS': '0',
            'form-MIN_NUM_FORMS': '0',
            'form-MAX_NUM_FORMS': '20',
        }
        for index in range(20):
            data.update({
                f'form-{index}-appliance_name': f'Load {index}',
                f'form-{index}-watts': '10',
                f'form-{index}-quantity': '1',
                f'form-{index}-hours_per_day': '1',
            })

        response = self.client.post(reverse('calculators:load_worksheet'), data)

        self.assertTrue(response.context['formset'].is_valid())
        self.assertEqual(response.context['total_daily_wh'], Decimal('200'))
        self.assertEqual(len(response.context['load_results']), 20)

    def test_zero_energy_worksheet_does_not_offer_sizing(self):
        response = self.client.post(
            reverse('calculators:load_worksheet'),
            {
                'form-TOTAL_FORMS': '1',
                'form-INITIAL_FORMS': '0',
                'form-MIN_NUM_FORMS': '0',
                'form-MAX_NUM_FORMS': '20',
                'form-0-appliance_name': 'Unused fan',
                'form-0-watts': '40',
                'form-0-quantity': '1',
                'form-0-hours_per_day': '0',
            },
        )

        self.assertEqual(response.context['total_daily_wh'], Decimal('0'))
        self.assertNotContains(response, 'daily_energy_use=0')


class InverterSizingTests(TestCase):
    def test_get_displays_inverter_sizing_form(self):
        response = self.client.get(reverse('calculators:inverter_sizing_calculator'))

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['inverter_result'])

    def test_valid_post_calculates_continuous_and_surge_requirements(self):
        response = self.client.post(
            reverse('calculators:inverter_sizing_calculator'),
            {
                'continuous_load_watts': '1600',
                'largest_starting_watts': '3000',
                'continuous_headroom_percent': '25',
            },
        )

        result = response.context['inverter_result']
        self.assertEqual(response.status_code, 200)
        self.assertEqual(result['recommended_continuous_watts'], Decimal('2000'))
        self.assertEqual(result['required_surge_watts'], Decimal('4600'))

    def test_invalid_continuous_load_is_rejected(self):
        response = self.client.post(
            reverse('calculators:inverter_sizing_calculator'),
            {
                'continuous_load_watts': '0',
                'largest_starting_watts': '0',
                'continuous_headroom_percent': '25',
            },
        )

        self.assertFalse(response.context['form'].is_valid())
        self.assertIsNone(response.context['inverter_result'])


class InverterInputValidationTests(TestCase):
    def test_starting_device_running_watts_cannot_exceed_total_load(self):
        response = self.client.post(reverse('calculators:inverter_sizing_calculator'), {
            'continuous_load_watts': '1000',
            'largest_starting_watts': '3000',
            'starting_load_running_watts': '1200',
            'continuous_headroom_percent': '25',
        })
        self.assertIsNone(response.context['inverter_result'])
        self.assertIn('starting_load_running_watts', response.context['form'].errors)

    def test_starting_watts_cannot_be_less_than_device_running_watts(self):
        response = self.client.post(reverse('calculators:inverter_sizing_calculator'), {
            'continuous_load_watts': '1600',
            'largest_starting_watts': '400',
            'starting_load_running_watts': '600',
            'continuous_headroom_percent': '25',
        })
        self.assertIsNone(response.context['inverter_result'])
        self.assertIn('largest_starting_watts', response.context['form'].errors)

    def test_equal_running_and_starting_watts_are_valid(self):
        response = self.client.post(reverse('calculators:inverter_sizing_calculator'), {
            'continuous_load_watts': '1600',
            'largest_starting_watts': '600',
            'starting_load_running_watts': '600',
            'continuous_headroom_percent': '25',
        })
        self.assertTrue(response.context['form'].is_valid())
        self.assertEqual(response.context['inverter_result']['required_surge_watts'], Decimal('1600'))


class CalculateInverterSizeTests(TestCase):
    def test_inverter_size_applies_headroom_and_starting_load(self):
        result = calculate_inverter_size(
            {
                'continuous_load_watts': Decimal('1600'),
                'largest_starting_watts': Decimal('3000'),
                'continuous_headroom_percent': Decimal('25'),
            },
        )

        self.assertEqual(result['recommended_continuous_watts'], Decimal('2000'))
        self.assertEqual(result['required_surge_watts'], Decimal('4600'))

    def test_surge_requirement_never_falls_below_running_load(self):
        result = calculate_inverter_size(
            {
                'continuous_load_watts': Decimal('1600'),
                'largest_starting_watts': Decimal('1000'),
                'continuous_headroom_percent': Decimal('25'),
            },
        )

        self.assertEqual(result['required_surge_watts'], Decimal('2600'))


class SimultaneousInverterSurgeTests(TestCase):
    def test_other_running_loads_are_included_during_startup(self):
        result = calculate_inverter_size({
            'continuous_load_watts': Decimal('1600'),
            'largest_starting_watts': Decimal('3000'),
            'starting_load_running_watts': Decimal('600'),
            'continuous_headroom_percent': Decimal('25'),
        })
        self.assertEqual(result['required_surge_watts'], Decimal('4000'))
        self.assertEqual(result['recommended_continuous_watts'], Decimal('2000'))

    def test_optional_running_watts_preserves_existing_estimate(self):
        result = calculate_inverter_size({
            'continuous_load_watts': Decimal('1600'),
            'largest_starting_watts': Decimal('3000'),
            'continuous_headroom_percent': Decimal('25'),
        })
        self.assertEqual(result['required_surge_watts'], Decimal('4600'))

    def test_surge_with_other_running_loads_through_view(self):
        response = self.client.post(reverse('calculators:inverter_sizing_calculator'), {
            'continuous_load_watts': '1600',
            'largest_starting_watts': '3000',
            'starting_load_running_watts': '600',
            'continuous_headroom_percent': '25',
        })
        self.assertEqual(response.context['inverter_result']['required_surge_watts'], Decimal('4000'))


class SystemSizingAssumptionsTests(TestCase):
    def test_results_explain_energy_and_capacity_assumptions(self):
        response = self.client.post(
            reverse('calculators:solar_system_sizing_calculator'),
            {
                'daily_energy_use': '2400',
                'peak_sun_hours': '5',
                'system_efficiency': '80',
                'autonomy_days': '2',
                'battery_voltage': '24',
                'usable_battery_percent': '75',
            },
        )
        result = response.context['sizing_result']
        self.assertEqual(result['required_array_watts'], Decimal('600'))
        self.assertEqual(result['required_usable_battery_wh'], Decimal('4800'))
        self.assertEqual(result['required_nominal_battery_wh'], Decimal('6400'))
        self.assertEqual(result['required_battery_ah'], Decimal('6400') / Decimal('24'))
        self.assertContains(response, 'Calculation Assumptions')
        self.assertContains(response, 'equivalent full-sun hours')
        self.assertContains(response, 'not applied a second time')


class CrossCalculatorRegressionTests(TestCase):
    def test_worksheet_daily_wh_matches_system_sizing_input(self):
        worksheet = self.client.post(reverse('calculators:load_worksheet'), {
            'form-TOTAL_FORMS': '2',
            'form-INITIAL_FORMS': '0',
            'form-MIN_NUM_FORMS': '0',
            'form-MAX_NUM_FORMS': '20',
            'form-0-appliance_name': 'Laptop',
            'form-0-watts': '65',
            'form-0-quantity': '2',
            'form-0-hours_per_day': '8',
            'form-1-appliance_name': 'Lights',
            'form-1-watts': '10',
            'form-1-quantity': '4',
            'form-1-hours_per_day': '5',
        })
        daily_wh = worksheet.context['total_daily_wh']
        self.assertEqual(daily_wh, Decimal('1240'))

        sizing = self.client.post(reverse('calculators:solar_system_sizing_calculator'), {
            'daily_energy_use': str(daily_wh),
            'peak_sun_hours': '5',
            'system_efficiency': '80',
            'autonomy_days': '2',
            'battery_voltage': '24',
            'usable_battery_percent': '80',
        })
        self.assertTrue(sizing.context['form'].is_valid())
        result = sizing.context['sizing_result']
        self.assertEqual(result['required_array_watts'], Decimal('310'))
        self.assertEqual(result['required_usable_battery_wh'], Decimal('2480'))
        self.assertEqual(result['required_nominal_battery_wh'], Decimal('3100'))
        self.assertEqual(result['required_battery_ah'], Decimal('3100') / Decimal('24'))

    def test_zero_autonomy_requires_no_battery_but_still_sizes_solar(self):
        response = self.client.post(reverse('calculators:solar_system_sizing_calculator'), {
            'daily_energy_use': '1200',
            'peak_sun_hours': '4',
            'system_efficiency': '75',
            'autonomy_days': '0',
            'battery_voltage': '12',
            'usable_battery_percent': '80',
        })
        self.assertTrue(response.context['form'].is_valid())
        result = response.context['sizing_result']
        self.assertEqual(result['required_array_watts'], Decimal('400'))
        self.assertEqual(result['required_usable_battery_wh'], Decimal('0'))
        self.assertEqual(result['required_nominal_battery_wh'], Decimal('0'))
        self.assertEqual(result['required_battery_ah'], Decimal('0'))


class CalculatorPresentationTests(TestCase):
    def test_single_calculator_fields_have_explicit_labels_and_help(self):
        for route in (
            'solar_savings_calculator', 'solar_system_sizing_calculator',
            'load_estimator', 'inverter_sizing_calculator',
        ):
            with self.subTest(route=route):
                response = self.client.get(reverse(f'calculators:{route}'))
                self.assertEqual(response.status_code, 200)
                for field in response.context['form']:
                    self.assertContains(response, f'for="{field.id_for_label}"')
                    if field.help_text:
                        self.assertContains(response, f'id="{field.auto_id}_helptext"')

    def test_invalid_calculators_display_errors_without_results(self):
        for route, result_id in (
            ('solar_savings_calculator', 'savings-results-title'),
            ('solar_system_sizing_calculator', 'sizing-results-title'),
            ('load_estimator', 'load-results-title'),
            ('inverter_sizing_calculator', 'inverter-results-title'),
        ):
            with self.subTest(route=route):
                response = self.client.post(reverse(f'calculators:{route}'), {})
                self.assertEqual(response.status_code, 200)
                self.assertFalse(response.context['form'].is_valid())
                self.assertContains(response, 'role="alert"')
                self.assertNotContains(response, f'id="{result_id}"')

    def test_worksheet_labels_and_management_errors_are_rendered(self):
        url = reverse('calculators:load_worksheet')
        response = self.client.get(url)
        for form in response.context['formset']:
            for field in form.visible_fields():
                self.assertContains(response, f'for="{field.id_for_label}"')
        invalid = self.client.post(url, {})
        self.assertTrue(invalid.context['formset'].non_form_errors())
        self.assertContains(invalid, 'role="alert"')
        self.assertNotContains(invalid, 'id="worksheet-results-title"')

    def test_sizing_handoff_prefills_energy(self):
        response = self.client.get(
            reverse('calculators:solar_system_sizing_calculator'),
            {'daily_energy_use': '1240'},
        )
        self.assertEqual(response.context['form']['daily_energy_use'].value(), '1240')
        self.assertContains(response, 'value="1240"')


class WorksheetExpansionTests(TestCase):
    def test_empty_row_template_and_add_control_are_rendered(self):
        response = self.client.get(reverse('calculators:load_worksheet'))
        self.assertContains(response, 'id="worksheet-empty-row"')
        self.assertContains(response, 'name="form-__prefix__-watts"')
        self.assertContains(response, 'for="id_form-__prefix__-watts"')
        self.assertContains(response, 'id="worksheet-add-row"')
        self.assertContains(response, 'load-worksheet.js')
        self.assertEqual(len(response.context['formset'].forms), 5)

    def test_expanded_rows_are_retained_on_validation_failure(self):
        data = {
            'form-TOTAL_FORMS': '6', 'form-INITIAL_FORMS': '0',
            'form-MIN_NUM_FORMS': '0', 'form-MAX_NUM_FORMS': '20',
            'form-5-appliance_name': 'Refrigerator',
            'form-5-watts': '100', 'form-5-quantity': '1',
            'form-5-hours_per_day': '25',
        }
        response = self.client.post(reverse('calculators:load_worksheet'), data)
        self.assertEqual(len(response.context['formset'].forms), 6)
        self.assertFalse(response.context['formset'].is_valid())
        self.assertContains(response, 'value="Refrigerator"')
        self.assertIsNone(response.context['total_daily_wh'])


class PrintableSizingEstimateTests(TestCase):
    def test_valid_estimate_contains_inputs_and_print_control(self):
        response = self.client.post(reverse('calculators:solar_system_sizing_calculator'), {
            'daily_energy_use': '2400', 'peak_sun_hours': '5',
            'system_efficiency': '80', 'autonomy_days': '2',
            'battery_voltage': '24', 'usable_battery_percent': '75',
        })
        self.assertTrue(response.context['form'].is_valid())
        self.assertContains(response, 'id="print-sizing-estimate"')
        self.assertContains(response, 'Design inputs')
        self.assertContains(response, '<dd>2400</dd>')
        self.assertContains(response, 'Calculation Assumptions')

    def test_invalid_estimate_has_no_print_control(self):
        response = self.client.post(reverse('calculators:solar_system_sizing_calculator'), {})
        self.assertNotContains(response, 'id="print-sizing-estimate"')
        self.assertNotContains(response, 'Design inputs')


class PrintableWorksheetTests(TestCase):
    def test_report_includes_original_inputs_and_print_action(self):
        response = self.client.post(reverse('calculators:load_worksheet'), {
            'form-TOTAL_FORMS': '1', 'form-INITIAL_FORMS': '0',
            'form-MIN_NUM_FORMS': '0', 'form-MAX_NUM_FORMS': '20',
            'form-0-appliance_name': 'Laptop', 'form-0-watts': '65',
            'form-0-quantity': '2', 'form-0-hours_per_day': '8',
        })
        self.assertEqual(response.context['total_daily_wh'], Decimal('1040'))
        self.assertContains(response, 'id="print-load-worksheet"')
        self.assertContains(response, '<td>65</td>')
        self.assertContains(response, '<td>2</td>')
        self.assertContains(response, '<td>8</td>')
        self.assertContains(response, 'daily_energy_use=1040')

    def test_empty_or_invalid_worksheet_has_no_print_action(self):
        url = reverse('calculators:load_worksheet')
        self.assertNotContains(self.client.get(url), 'id="print-load-worksheet"')
        self.assertNotContains(self.client.post(url, {}), 'id="print-load-worksheet"')
        blank = self.client.post(url, {
            'form-TOTAL_FORMS': '1', 'form-INITIAL_FORMS': '0',
            'form-MIN_NUM_FORMS': '0', 'form-MAX_NUM_FORMS': '20',
        })
        self.assertNotContains(blank, 'id="print-load-worksheet"')
