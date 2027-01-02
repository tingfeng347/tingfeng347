"""Keep the badge stack anchored and reveal it alongside the contribution preview."""

import datetime as dt
import re
import unittest
import xml.etree.ElementTree as ET

from test_dashboard_motion import dashboard


class IntroMotionTests(unittest.TestCase):
    def test_preview_is_embedded_and_keeps_its_styles_isolated(self):
        ns = {"s": dashboard.SVG_NS}
        for theme, filenames in dashboard.CONTRIBUTION_THEMES.items():
            for filename in filenames:
                with self.subTest(theme=theme, filename=filename):
                    panel = ET.fromstring(f'<svg xmlns="{dashboard.SVG_NS}">'
                                          f'{dashboard.contribution_preview(theme, 4.5, filename)}</svg>')
                    group = panel.find('s:g', ns)
                    self.assertEqual(group.get('style'), 'animation-delay:4.500s')
                    self.assertEqual(group.get('data-contrib-theme'), filename)
                    chart = group.find('s:svg', ns)
                    self.assertEqual(chart.get('class'), 'contrib-art')
                    animations = chart.findall('.//s:animate', ns) + chart.findall('.//s:animateTransform', ns)
                    self.assertGreater(len(animations), 0)
                    for animation in animations:
                        self.assertEqual(animation.get('repeatCount'), '1')
                        self.assertEqual(animation.get('fill'), 'freeze')
                        self.assertEqual(animation.get('begin'), '4.930s')
                        self.assertEqual(animation.get('dur'), '3s')
                        parent = next(n for n in chart.iter() if animation in list(n))
                        initial_value = animation.get('values').split(';')[0]
                        if animation.get('type'):
                            initial_value = f"{animation.get('type')}({initial_value})"
                        self.assertEqual(parent.get(animation.get('attributeName')), initial_value)
                    self.assertFalse(chart.findall('s:rect[@class="fill-bg"]', ns))
                    css = chart.find('s:style', ns).text
                    self.assertIn('.contrib-art *{', css)
                    self.assertIn('.contrib-art .fill-fg{', css)
                    self.assertLessEqual(float(chart.get('x')) + float(chart.get('width')), dashboard.W - 20)

    def test_theme_is_selected_at_generation_time(self):
        from unittest.mock import patch
        for theme, choices in dashboard.CONTRIBUTION_THEMES.items():
            with patch.object(dashboard.random, 'choice', return_value=choices[-1]) as choose:
                svg = dashboard.contribution_preview(theme, 0)
                choose.assert_called_once_with(choices)
                self.assertIn(f'data-contrib-theme="{choices[-1]}"', svg)

    def test_intro_is_anchored_and_chart_enters_alongside_badges(self):
        data = dict(top_starred=[], since='2023', languages=[], contributions=0,
                    commits=0, repos=0, prs=0, stars=0, weeks=[], active_days=0)
        badges = [[('fallback', 'Python', 60, 20, '3572A5')] * 3] * 3
        ns = {'s': dashboard.SVG_NS}
        sources = [(dashboard.render('dark', data, 'test', dt.date(2026, 10, 18), badges), 9)]
        sources.extend(((dashboard.OUT / f'terminal-{theme}.svg').read_text(encoding='utf-8'),
                        sum(map(len, dashboard.BADGE_ROWS))) for theme in dashboard.THEMES)
        for source, expected_badges in sources:
            root = ET.fromstring(source)
            css = root.find('s:style', ns).text
            intro = root.find('s:g[@class="intro-layout"]', ns)
            self.assertIsNone(intro.get('transform'))
            self.assertIsNone(intro.find('.//s:rect[@class="typing-caret"]', ns))
            rows = {}
            for wrapper in intro.findall('s:g', ns):
                x, y = map(float, re.search(r'translate\(([^)]+)\)', wrapper.get('transform'))[1].split(','))
                rows.setdefault(y, []).append(x)
            self.assertTrue(rows)
            for positions in rows.values():
                self.assertEqual(positions[0], dashboard.X0)
                self.assertEqual(positions, sorted(positions))
            badge_nodes = intro.findall('.//s:g[@class="badge"]', ns)
            self.assertEqual(len(badge_nodes), expected_badges)
            delays = [float(re.search(r'([\d.]+)s', b.get('style'))[1]) for b in badge_nodes]
            for i, delay in enumerate(delays):
                self.assertAlmostEqual(delay, dashboard.BADGE_START + i * dashboard.BADGE_STAGGER)
            last_badge_end = delays[-1] + dashboard.BADGE_FADE
            preview = root.find('s:g[@class="contrib-preview"]', ns)
            preview_start = float(re.search(r'([\d.]+)s', preview.get('style'))[1])
            self.assertGreater(preview_start, delays[0])
            self.assertLess(preview_start, last_badge_end)
            self.assertAlmostEqual(preview_start, dashboard.CONTRIB_START)
            first_command = root.find('.//s:clipPath[@id="cc0"]/s:rect', ns)
            command_start = float(re.search(r'linear ([\d.]+)s', first_command.get('style'))[1])
            self.assertAlmostEqual(command_start, last_badge_end + .10 + dashboard.TYPE_LEAD)
            self.assertNotIn('intro-dock', css)
            self.assertNotIn('badge-caret', css)
            self.assertIn('from{opacity:0;transform:translateY(5px)}', css)
            self.assertIn('.contrib-preview{opacity:1;', css)
            self.assertIn('@media (prefers-reduced-motion:reduce)', css)
            self.assertNotIn('.contrib-motion{display:none}', css)

    def test_mobile_uses_the_same_badge_and_command_timing(self):
        data = dict(top_starred=[], since='2023', languages=[], contributions=0,
                    commits=0, repos=0, prs=0, stars=0, weeks=[], active_days=0)
        badges = [[('fallback', 'Python', 60, 20, '3572A5')] * 3] * 3
        ns = {'s': dashboard.SVG_NS}
        sources = [dashboard.render_mobile('dark', data, 'test', dt.date(2026, 10, 18), badges)]
        sources.extend((dashboard.OUT / f'terminal-{theme}-mobile.svg').read_text(encoding='utf-8')
                       for theme in dashboard.THEMES)
        for source in sources:
            root = ET.fromstring(source)
            nodes = root.findall('.//s:g[@class="badge"]', ns)
            for i, node in enumerate(nodes):
                delay = float(re.search(r'([\d.]+)s', node.get('style'))[1])
                self.assertAlmostEqual(delay, dashboard.BADGE_START + i * dashboard.BADGE_STAGGER)
            clip = root.find('.//s:clipPath[@id="mcc0"]/s:rect', ns)
            start = float(re.search(r'linear ([\d.]+)s', clip.get('style'))[1])
            self.assertAlmostEqual(start, dashboard.badge_reveal_end(dashboard.BADGE_START, len(nodes))
                                   + .10 + dashboard.TYPE_LEAD)


if __name__ == '__main__':
    unittest.main()
