#-*- coding: utf-8 -*-
from django.core.cache import cache
from django.urls import reverse

from main.models import Resource, ResourceThematic, ThematicArea
from utils.tests import BaseTestCase


class ReportsThematicFilterTest(BaseTestCase):
    """
    Thematic area filter/report on sources with and without thematic areas
    """

    def setUp(self):
        super(ReportsThematicFilterTest, self).setUp()
        # additional_user_info caches profile data per user id
        cache.clear()
        self.user = self.login_editor()
        self.url = reverse('reports:list_reports')

        self.thematic_a = ThematicArea.objects.create(acronym='TA', name='Thematic A')
        self.thematic_b = ThematicArea.objects.create(acronym='TB', name='Thematic B')

        for title, thematic in (('Resource A', self.thematic_a), ('Resource B', self.thematic_b)):
            resource = Resource.objects.create(
                status=1, title=title, link='http://example.com', originator='BIREME',
                abstract='Abstract', created_by=self.user, cooperative_center_code='BR1.1',
            )
            ResourceThematic.objects.create(content_object=resource, thematic_area=thematic)

    def get_report(self, **params):
        return self.client.get(self.url, params)

    def test_thematic_filter_on_source_without_thematics_is_not_available(self):
        for source in ('reference', 'title'):
            for report in ('1', '2', '3', '4', '6'):
                with self.subTest(source=source, report=report):
                    response = self.get_report(source=source, report=report,
                                               filter_thematic=self.thematic_a.pk)
                    self.assertEqual(response.status_code, 200)
                    self.assertTrue(response.context['combination_not_available'])
                    self.assertFalse(response.context['report_rows'])
                    self.assertContains(response, 'id="report_message"')

    def test_thematic_report_on_source_without_thematics_is_not_available(self):
        for source in ('reference', 'title'):
            with self.subTest(source=source):
                response = self.get_report(source=source, report='5')
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['combination_not_available'])

    def test_source_without_thematics_and_no_thematic_filter_still_runs(self):
        response = self.get_report(source='reference', report='2')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['combination_not_available'])

    def test_thematic_filter_by_cooperative_center(self):
        response = self.get_report(source='resource', report='2', filter_thematic=self.thematic_a.pk)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['combination_not_available'])
        rows = list(response.context['report_rows'])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['cooperative_center_code'], 'BR1.1')
        self.assertEqual(rows[0]['total'], 1)

    def test_entry_year_and_month_reports_run(self):
        for report, key in (('3', 'year'), ('4', 'month')):
            with self.subTest(report=report):
                response = self.get_report(source='resource', report=report)
                self.assertEqual(response.status_code, 200)
                rows = list(response.context['report_rows'])
                self.assertEqual(len(rows), 1)
                self.assertIsNotNone(rows[0][key])
                self.assertEqual(rows[0]['total'], 2)

    def test_entry_year_report_filters_by_thematic_not_status(self):
        # with no status param, the old code filtered thematics by None and returned no rows
        response = self.get_report(source='resource', report='3', filter_thematic=self.thematic_b.pk)
        self.assertEqual(response.status_code, 200)
        rows = list(response.context['report_rows'])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['total'], 1)

    def test_status_report_with_thematic_filter(self):
        response = self.get_report(source='resource', report='6', filter_thematic=self.thematic_a.pk)
        self.assertEqual(response.status_code, 200)
        rows = list(response.context['report_rows'])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['status'], 1)
        self.assertEqual(rows[0]['total'], 1)

    def test_thematic_report_on_resource(self):
        response = self.get_report(source='resource', report='5')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['combination_not_available'])
        self.assertEqual(len(response.context['report_rows']), 2)

    def test_csv_export_without_rows_returns_html(self):
        response = self.get_report(source='reference', report='2', export='csv',
                                   filter_thematic=self.thematic_a.pk)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response['Content-Type'].startswith('text/html'))
        self.assertTrue(response.context['combination_not_available'])

    def test_csv_export_with_rows(self):
        response = self.get_report(source='resource', report='2', export='csv')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv')
        self.assertIn('BR1.1', response.content.decode())
