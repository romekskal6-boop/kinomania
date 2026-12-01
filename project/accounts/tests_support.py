from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .models import ContactMessage, SupportReply


class SupportCenterTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user('alice396', password='testpass123')
        self.bob = User.objects.create_user('bob396', password='testpass123')
        self.staff = User.objects.create_user('staff396', password='testpass123', is_staff=True)
        self.ticket = ContactMessage.objects.create(user=self.alice, name='Ala', email='ala@example.com', topic='Inne pytanie', message='To jest przykladowe zgloszenie')

    def test_login_required(self):
        self.assertEqual(self.client.get(reverse('support_my_tickets')).status_code, 302)

    def test_owner_sees_own_ticket(self):
        self.client.force_login(self.alice)
        self.assertContains(self.client.get(reverse('support_my_tickets')), self.ticket.topic)
        self.assertEqual(self.client.get(reverse('support_ticket_detail', args=[self.ticket.pk])).status_code, 200)

    def test_other_customer_cannot_read(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(reverse('support_ticket_detail', args=[self.ticket.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse('support_my_tickets')), self.ticket.topic)

    def test_customer_cannot_reply(self):
        self.client.force_login(self.alice)
        r = self.client.post(reverse('support_ticket_detail', args=[self.ticket.pk]), {'body':'Fake','status':'ANSWERED'})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(SupportReply.objects.count(), 0)

    def test_customer_cannot_access_staff_queue(self):
        self.client.force_login(self.alice)
        self.assertEqual(self.client.get(reverse('support_staff_tickets')).status_code, 403)

    def test_staff_can_reply_and_customer_reads_it(self):
        self.client.force_login(self.staff)
        r = self.client.post(reverse('support_ticket_detail', args=[self.ticket.pk]), {'body':'Odpowiedz z obslugi','status':'ANSWERED'})
        self.assertEqual(r.status_code, 302)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, 'ANSWERED')
        self.client.force_login(self.alice)
        self.assertContains(self.client.get(reverse('support_ticket_detail', args=[self.ticket.pk])), 'Odpowiedz z obslugi')

    def test_invalid_status_rejected(self):
        self.client.force_login(self.staff)
        self.client.post(reverse('support_ticket_detail', args=[self.ticket.pk]), {'body':'Test','status':'INVALID'})
        self.assertEqual(SupportReply.objects.count(), 0)

    def test_close_updates_legacy_resolved(self):
        self.client.force_login(self.staff)
        self.client.post(reverse('support_ticket_detail', args=[self.ticket.pk]), {'status':'CLOSED'})
        self.ticket.refresh_from_db()
        self.assertTrue(self.ticket.resolved)

    def test_anonymous_contact_is_not_claimed_by_email(self):
        anonymous = ContactMessage.objects.create(name='Anon', email=self.alice.email or 'x@example.com', topic='Inne pytanie', message='Zgloszenie anonimowe')
        self.client.force_login(self.alice)
        self.assertNotContains(self.client.get(reverse('support_my_tickets')), 'Zgloszenie anonimowe')

    def test_staff_can_view_anonymous_ticket(self):
        t = ContactMessage.objects.create(name='Anon', email='anon@example.com', topic='Problem techniczny', message='Zgloszenie anonimowe')
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse('support_ticket_detail', args=[t.pk])).status_code, 200)
