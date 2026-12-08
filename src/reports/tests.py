#-*- coding: utf-8 -*-
from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache
from django.urls import reverse
from django.utils import translation
from model_bakery import baker

from leisref.models import Act
from main.models import Resource, ResourceThematic, ThematicArea
from utils.templatetags.app_filters import display_act_status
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


class ReportsLegislationSourceTest(BaseTestCase):
    """
    Legislation (leisref.Act) as a report source
    """

    def setUp(self):
        super(ReportsLegislationSourceTest, self).setUp()
        # additional_user_info caches profile data per user id
        cache.clear()
        self.user = self.login_editor()
        self.url = reverse('reports:list_reports')

        self.thematic_a = ThematicArea.objects.create(acronym='TA', name='Thematic A')
        self.thematic_b = ThematicArea.objects.create(acronym='TB', name='Thematic B')

        self.act_published = self.make_act(status=1)
        self.act_draft = self.make_act(status=-1)
        self.act_related = self.make_act(status=-2)
        ResourceThematic.objects.create(content_object=self.act_published, thematic_area=self.thematic_a)
        ResourceThematic.objects.create(content_object=self.act_draft, thematic_area=self.thematic_b)

    def make_act(self, **kwargs):
        if not hasattr(self, '_act_region'):
            self._act_region = baker.make('leisref.ActCountryRegion', name='Brasil', language='pt-br')
            self._act_type = baker.make('leisref.ActType', name='Lei', language='pt-br')
        defaults = {'scope_region': self._act_region, 'act_type': self._act_type,
                    'act_number': '', 'title': '', 'issue_date': None,
                    'cooperative_center_code': 'BR1.1', 'created_by': self.user}
        defaults.update(kwargs)
        return baker.make('leisref.Act', **defaults)

    def get_report(self, **params):
        # force English so the status labels are predictable
        return self.client.get(self.url, params, HTTP_ACCEPT_LANGUAGE='en')

    def get_rows(self, **params):
        response = self.get_report(source='act', **params)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['combination_not_available'])
        return list(response.context['report_rows'])

    def test_reports_run_for_legislation(self):
        rows = self.get_rows(report='1')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['user'], self.user.username)
        self.assertEqual(rows[0]['total_created'], 3)

        rows = self.get_rows(report='2')
        self.assertEqual(rows, [{'cooperative_center_code': 'BR1.1', 'total': 3}])

        for report in ('3', '4'):
            with self.subTest(report=report):
                rows = self.get_rows(report=report)
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]['total'], 3)

        rows = self.get_rows(report='6')
        self.assertEqual({row['status']: row['total'] for row in rows}, {1: 1, -1: 1, -2: 1})

    def test_thematic_report_for_legislation(self):
        rows = self.get_rows(report='5')
        self.assertEqual({row['thematic'].pk: row['total'] for row in rows},
                         {self.thematic_a.pk: 1, self.thematic_b.pk: 1})

    def test_thematic_filter_for_legislation(self):
        rows = self.get_rows(report='1', filter_thematic=self.thematic_a.pk)
        self.assertEqual(rows[0]['total_created'], 1)

        for report in ('2', '3', '4', '6'):
            with self.subTest(report=report):
                rows = self.get_rows(report=report, filter_thematic=self.thematic_a.pk)
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]['total'], 1)

        rows = self.get_rows(report='6', filter_thematic=self.thematic_a.pk)
        self.assertEqual(rows[0]['status'], 1)

    def test_status_report_uses_act_labels(self):
        response = self.get_report(source='act', report='6')
        self.assertEqual(response.status_code, 200)
        # look only at the result table cells: "Draft"/"Published" also appear in the status filter
        content = response.content.decode()
        for label in ('Published', 'Draft', 'Related'):
            self.assertRegex(content, r'<td>\s*{0}\s*</td>'.format(label))
        self.assertNotRegex(content, r'<td>\s*Admitted\s*</td>')

    def test_csv_export_for_legislation(self):
        response = self.get_report(source='act', report='2', export='csv')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv')
        self.assertIn('BR1.1', response.content.decode())

    def test_source_option_selected(self):
        response = self.get_report(source='act', report='2')
        self.assertContains(response, '<option value="act" selected="true">')

    def test_act_delete_cascades_thematics(self):
        c_type = ContentType.objects.get_for_model(Act)
        act_id = self.act_published.pk
        self.act_published.delete()
        self.assertFalse(ResourceThematic.objects.filter(object_id=act_id, content_type=c_type).exists())

    def test_display_act_status_filter(self):
        with translation.override('en'):
            self.assertEqual(display_act_status(-2), 'Related')
            self.assertEqual(display_act_status(1), 'Published')
        self.assertEqual(display_act_status(99), 99)

    def test_report_headers_are_translated(self):
        response = self.client.get(self.url, {'source': 'act', 'report': '1'}, HTTP_ACCEPT_LANGUAGE='pt-br')
        self.assertEqual([str(header) for header in response.context['report_headers']],
                         ['Usuário', 'Total criados', 'Total atualizados', 'Total'])
        for header in ('<th>Total criados</th>', '<th>Total atualizados</th>'):
            self.assertContains(response, header)
        # year filter label
        self.assertContains(response, 'Ano:')

    def test_report_headers_follow_row_keys(self):
        response = self.get_report(source='act', report='2')
        self.assertEqual([str(header) for header in response.context['report_headers']],
                         ['Cooperative center', 'Total'])
