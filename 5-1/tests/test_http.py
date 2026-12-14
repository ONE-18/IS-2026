"""Pruebas reales contra nginx; ejecutar mediante el servicio tests de Compose."""
import os
import unittest
import urllib.request

BASE = os.environ.get('BASE_URL', 'http://127.0.0.1')


class HTTPTests(unittest.TestCase):
    def test_native_video_page(self):
        with urllib.request.urlopen(BASE + '/video5/', timeout=10) as response:
            page = response.read().decode()
        self.assertIn('<video', page)
        for extension in ('mp4', 'webm', 'ogv'):
            self.assertIn('.' + extension, page)
        self.assertNotIn('application/x-shockwave-flash', page)

    def test_partial_download(self):
        request = urllib.request.Request(BASE + '/video5/big_buck_bunny.mp4', headers={'Range': 'bytes=1000-1999'})
        with urllib.request.urlopen(request, timeout=10) as response:
            self.assertEqual(response.status, 206)
            self.assertTrue(response.headers['Content-Range'].startswith('bytes 1000-1999/'))
            self.assertEqual(len(response.read()), 1000)

    def test_players_are_available(self):
        for path in ('/video5/videojs.html', '/videojsHLS/', '/videojsHLS/indexABR.html', '/videojsHLS/envivo.html', '/dash.html'):
            with self.subTest(path=path), urllib.request.urlopen(BASE + path, timeout=10) as response:
                self.assertEqual(response.status, 200)
                self.assertNotIn('URL-a-averiguar', response.read().decode())


if __name__ == '__main__':
    unittest.main(verbosity=2)
