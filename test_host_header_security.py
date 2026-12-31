#!/usr/bin/env python
"""
Test script to verify Host Header Attack protection is working
"""

import os
import sys
import django
from django.test import TestCase, RequestFactory
from django.conf import settings

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'saas_chatbot.settings')
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

django.setup()

from core.shared.middleware.security import HostHeaderValidationMiddleware


class HostHeaderSecurityTest(TestCase):
    """Test Host Header Attack protection"""

    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = HostHeaderValidationMiddleware(lambda r: None)

    def test_valid_host_allowed(self):
        """Test that valid hosts are allowed"""
        # Test with a valid host from ALLOWED_HOSTS
        request = self.factory.get('/', HTTP_HOST='localhost:8000')
        response = self.middleware.process_request(request)

        # Should return None (allowed to continue)
        self.assertIsNone(response)

    def test_invalid_host_blocked(self):
        """Test that invalid hosts are blocked"""
        # Test with a malicious host header
        request = self.factory.get('/', HTTP_HOST='malicious-site.com')
        response = self.middleware.process_request(request)

        # Should return a 400 Bad Request response
        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Invalid Host header", response.content.decode())

    def test_subdomain_wildcard_support(self):
        """Test that wildcard subdomains work correctly"""
        # Test with a subdomain that should be allowed via .example.com
        request = self.factory.get('/', HTTP_HOST='api.example.com')
        response = self.middleware.process_request(request)

        # Should be allowed due to .example.com in ALLOWED_HOSTS
        self.assertIsNone(response)

    def test_host_header_attack_simulation(self):
        """Simulate a Host Header Attack"""
        attack_hosts = [
            'evil.com',
            'phishing-site.net',
            'password-reset.malicious.com',
            'attacker-controlled.domain',
        ]

        for malicious_host in attack_hosts:
            with self.subTest(host=malicious_host):
                request = self.factory.get('/reset-password', HTTP_HOST=malicious_host)
                response = self.middleware.process_request(request)

                # All attacks should be blocked
                self.assertIsNotNone(response, f"Host {malicious_host} was not blocked!")
                self.assertEqual(response.status_code, 400)

    def test_port_handling(self):
        """Test that ports are handled correctly"""
        # Test with port in host header
        request = self.factory.get('/', HTTP_HOST='localhost:8000')
        response = self.middleware.process_request(request)

        # Should be allowed (port should be stripped for comparison)
        self.assertIsNone(response)

    def test_x_forwarded_for_logging(self):
        """Test that X-Forwarded-For is properly handled in logging"""
        request = self.factory.get('/',
                                 HTTP_HOST='evil.com',
                                 HTTP_X_FORWARDED_FOR='192.168.1.100, 10.0.0.1')

        # Get the client IP as the middleware would
        client_ip = self.middleware.get_client_ip(request)

        # Should extract the first IP from X-Forwarded-For
        self.assertEqual(client_ip, '192.168.1.100')


def run_security_tests():
    """Run the security tests manually"""
    print("🔒 Running Host Header Attack Security Tests...")
    print("=" * 60)

    # Import test discovery
    from django.test.utils import get_runner
    from django.conf import settings

    test_runner = get_runner(settings)()
    failures = test_runner.run_tests(['test_host_header_security'])

    if failures:
        print(f"❌ {failures} test(s) failed!")
        return False
    else:
        print("✅ All security tests passed!")
        return True


if __name__ == '__main__':
    # Print configuration info
    print("Current ALLOWED_HOSTS configuration:")
    print(f"  {settings.ALLOWED_HOSTS}")
    print(f"USE_X_FORWARDED_HOST: {settings.USE_X_FORWARDED_HOST}")
    print()

    # Run the tests
    success = run_security_tests()

    if success:
        print()
        print("🛡️  Host Header Attack protection is ACTIVE and working!")
        print("✅ Your Django application is now protected against Host Header Attacks.")
    else:
        print()
        print("⚠️  Some security tests failed. Please review the configuration.")

    sys.exit(0 if success else 1)