import io
import os
import tarfile
import tempfile
import unittest as ut
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from shutil import rmtree

import check_empty as c
from check_empty import archives
from check_empty.__main__ import _p, main  # ruff: ignore[import-private-name]
from check_empty.reporter import exceptions


class TestModule(ut.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._dir = d = __import__('tempfile').mkdtemp()
        cls._dirp = Path(d)

    @classmethod
    def tearDownClass(cls):
        __import__('shutil').rmtree(cls._dir)

    def test_main(self):
        self.assertEqual(main(('',)), 4)
        b = self._dirp
        p = b / 'foo.dat'
        p.write_bytes(b'stuff')
        n = str(p)
        s = io.StringIO()
        t = str(b / 'nonexistent.txt')
        with redirect_stdout(s):
            self.assertEqual(main(('--quiet', '--may-not-exist', n)), 1)
        self.assertEqual(
            s.getvalue(),
            '\nAll files were found\n1 offending file\nTotal size: 5 bytes\n',
        )
        s = io.StringIO()
        with redirect_stdout(s):
            self.assertEqual(main(('--clear', '-V', n, t)), 5)
            v = s.getvalue()
        for x in (
            'Cleared: ',
            '(5 bytes)',
            '1 offending file',
            'nonexistent.txt',
            'foo.dat',
        ):
            self.assertIn(x, v)
        self.assertEqual(p.read_bytes(), b'')
        self.assertEqual(main((t,)), 4)
        self.assertEqual(main(('-m', t, '-QQ')), 0)

    def test_p(self):
        self.assertEqual(_p.prog, 'check-empty')
        with self.assertRaises(SystemExit) as e:
            _p.parse_args(('-h',))
        self.assertEqual(e.exception.code, 0)
        s = io.StringIO()
        with self.assertRaises(SystemExit) as e, redirect_stdout(s):
            _p.parse_args(('-v',))
        self.assertEqual('check-empty v' + c.__version__, s.getvalue().strip())
        self.assertEqual(e.exception.code, 0)
        self.assertEqual(_p.parse_args(('-c', '--verbose', '')).clear, True)

    def test_check(self):
        b = self._dirp
        p = b / 'bar.txt'
        p.write_text('spam')
        self.assertEqual(c.check((str(p),), verbosity=0), 1)
        self.assertEqual(c.check(i for i in [p]), 1)
        with (b / 'baz.bin').open('wb') as f:
            self.assertIn(c.check([p, f.fileno(), -1], verbosity=1), {5, 9})
        self.assertEqual(c.check({p}, clear=True, verbosity=4), 1)
        self.assertEqual(c.check((p, 'what'), verbosity=3), 4)

    def test_glob(self):
        b = self._dirp
        (b / 't1.log').write_bytes(b'')
        a = b / 'sub' / 't2.log'
        a.parent.mkdir()
        a.write_bytes(b'')
        (b / 'sub' / 't3.log').write_bytes(b'')
        (b / 't.log').write_bytes(b'')
        (b / 't4.txt').write_bytes(b'a')
        (b / 'u5.log').write_bytes(b'b')
        self.assertEqual(c.check((), (b.resolve().name + '/**/t*.log',)), 0)


class TestHandler(ut.TestCase):
    """Tests for check_empty.Handler."""

    def setUp(self):
        self._dir = tempfile.mkdtemp()
        self._dirp = Path(self._dir)

    def tearDown(self):
        rmtree(self._dir)

    def test_e_attr_string(self):
        h = c.Handler(None, None, 'some/path')
        self.assertEqual(h.e, 'some/path')
        self.assertIs(h.e, h.e)

    def test_e_attr_nonnegative_fd(self):
        h = c.Handler(None, None, 5)
        self.assertEqual(h.e, 'fd: 5')

    def test_e_attr_negative_fd(self):
        h = c.Handler(None, None, -1)
        self.assertEqual(h.e, 'invalid fd (negative): -1')

    def test_enter_resets_c(self):
        h = c.Handler(None, None, 'x')
        h.c = True
        with h as ctx:
            self.assertIs(ctx, h)
            self.assertFalse(h.c)

    def test_exit_no_exception(self):
        h = c.Handler(None, None, 'x')
        with h:
            pass
        self.assertEqual(h.c, False)

    def test_exit_non_oserror(self):
        h = c.Handler(None, None, 'x')
        with self.assertRaises(ValueError), h:
            raise ValueError
        self.assertFalse(h.c)

    def test_exit_enoent_calls_j(self):
        calls = []
        h = c.Handler(calls.append, calls.append, 'missing')
        with h:
            raise OSError(c.constants.ENOENT, 'nope')
        self.assertTrue(h.c)
        self.assertEqual(calls, ['missing'])

    def test_exit_other_oserror_calls_f(self):
        j_calls, f_calls = [], []
        h = c.Handler(j_calls.append, f_calls.append, 'bad')
        with h:
            raise OSError(5, 'io')
        self.assertTrue(h.c)
        self.assertEqual(j_calls, [])
        self.assertEqual(len(f_calls), 1)
        self.assertIsInstance(f_calls[0], OSError)

    def test_o_clears_file(self):
        p = self._dirp / 'f.txt'
        p.write_bytes(b'hello')
        h = c.Handler(None, None, str(p))
        h.o()
        self.assertEqual(p.read_bytes(), b'')


class TestConstants(ut.TestCase):
    def test_values(self):
        import stat

        self.assertEqual(c.constants.TYPE_MASK, 0xF000)
        self.assertEqual(c.constants.S_IFDIR, stat.S_IFDIR)
        self.assertEqual(c.constants.ENOENT, 2)

    def test_recurse_into_flags(self):
        r = c.constants.RecurseInto
        self.assertEqual(r.NONE, 0)
        self.assertEqual(r.ZIP, 1)
        self.assertEqual(r.TAR, 2)
        self.assertEqual(r.RAR, 4)
        self.assertEqual(r.Z7, 8)
        self.assertEqual(r.TYPICAL, 15)
        self.assertEqual(r.AR, 16)
        self.assertEqual(r.LZH, 32)
        self.assertEqual(r.ACE, 64)
        self.assertEqual(r.ALL, 127)
        self.assertEqual(r.ALL, r.TYPICAL | r.AR | r.LZH | r.ACE)

    def test_archive_formats_order(self):
        r = c.constants.RecurseInto
        self.assertEqual(
            c.constants.ARCHIVE_FORMATS, (r.ZIP, r.TAR, r.RAR, r.Z7, r.AR, r.LZH, r.ACE)
        )

    def test_dirfd_unsupported(self):
        err = c.constants.DIRFD_UNSUPPORTED
        self.assertIsInstance(err, (SystemError, NotImplementedError))


class TestDictReporter(ut.TestCase):
    def test_default_keys(self):
        r = c.reporter.dct.DictReporter()
        self.assertEqual(len(r.keys), r.KEYNAME_LENGTH)
        self.assertEqual(r.keys[0], 'not_found')
        self.assertEqual(r.keys[-1], 'cleared')

    def test_custom_keys(self):
        keys = tuple(f'k{i}' for i in range(13))
        r = c.reporter.dct.DictReporter(keys)
        self.assertEqual(r.keys, keys)

    def test_custom_keys_wrong_length(self):
        with self.assertRaises(exceptions.IncorrectKeynamesLength):
            c.reporter.dct.DictReporter(('a', 'b'))

    def test_custom_keys_wrong_type(self):
        with self.assertRaises(exceptions.IncorrectKeynamesType):
            c.reporter.dct.DictReporter((1,) * 13)  # ty: ignore[invalid-argument-type]

    def test_custom_keys_non_iterable(self):
        with self.assertRaises(exceptions.IncorrectKeynamesType):
            c.reporter.dct.DictReporter(42)  # ty: ignore[invalid-argument-type]

    def test_out_fallback_raises(self):
        r = c.reporter.dct.DictReporter()
        with self.assertRaises(exceptions.NoOutputMapping):
            r.out_fallback()


class TestSelfReporter(ut.TestCase):
    def test_out_fallback(self):
        r = c.reporter.dct.SelfReporter()
        self.assertIs(r.out_fallback(), r.__dict__)


class TestDelayedReporter(ut.TestCase):
    def test_do_report_no_report(self):
        r = c.reporter.DelayedReporter()
        with self.assertRaises(exceptions.NoReport):
            r.do_report()

    def test_do_report_twice(self):
        r = c.reporter.DelayedReporter()
        s = io.StringIO()
        r.to(s)
        r.report([''], [''], [''], [''], [], [], 0, 0, 0, 0, 0, 0, 1, False)
        r.do_report()
        n = len(s.getvalue())
        r.do_report()
        self.assertGreater(len(s.getvalue()), n)

    def test_no_report_exception_message(self):
        e = exceptions.NoReport(c.reporter.DelayedReporter())
        self.assertEqual(str(e), 'nothing to report')


class TestReporterCalculateResult(ut.TestCase):
    def test_default(self):
        self.assertEqual(
            c.reporter.abcdef.ReporterABC.calculate_result(False, False, False), 0
        )
        self.assertEqual(
            c.reporter.abcdef.ReporterABC.calculate_result(True, False, False), 1
        )
        self.assertEqual(
            c.reporter.abcdef.ReporterABC.calculate_result(False, True, False), 4
        )
        self.assertEqual(
            c.reporter.abcdef.ReporterABC.calculate_result(False, False, True), 8
        )
        self.assertEqual(
            c.reporter.abcdef.ReporterABC.calculate_result(True, True, True), 13
        )

    def test_bit_positions(self):
        self.assertEqual(
            c.reporter.abcdef.ReporterABC.calculate_result(True, False, False) & 1, 1
        )
        self.assertEqual(
            c.reporter.abcdef.ReporterABC.calculate_result(False, True, False) & 4, 4
        )
        self.assertEqual(
            c.reporter.abcdef.ReporterABC.calculate_result(False, False, True) & 8, 8
        )


class TestReporterOutput(ut.TestCase):
    def setUp(self):
        self._dir = tempfile.mkdtemp()
        self._dirp = Path(self._dir)
        self._r = c.reporter.Reporter()

    def tearDown(self):
        rmtree(self._dir)

    def test_reset_out_closes_custom(self):
        s = io.StringIO()
        self._r.to(s)
        self._r.reset_out()
        self.assertIsNone(self._r.o)
        self.assertTrue(s.closed)

    def test_reset_out_keeps_stdout(self):
        import sys

        self._r.to(sys.stdout)
        self._r.reset_out()
        self.assertIsNone(self._r.o)
        self.assertFalse(sys.stdout.closed)

    def test_verbosity_zero_no_output(self):
        s = io.StringIO()
        self._r.to(s)
        self._r.report(
            [''],
            [''],
            [''],
            [''],
            [],
            [],
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            False,
        )
        self.assertEqual(s.getvalue(), '')

    def test_verbosity_full_output(self):
        s = io.StringIO()
        self._r.to(s)
        self._r.report(
            ['', 'missing.txt'],
            ['', 'dir'],
            ['', 'empty.txt'],
            ['', 'arch.zip'],
            [('nonempty.txt', 7)],
            [],
            1,
            1,
            0,
            1,
            2,
            7,
            5,
            True,
        )
        out = s.getvalue()
        for expected in (
            'missing.txt',
            'empty.txt',
            'nonempty.txt',
            '7 bytes',
            'Cleared: ',
            'Not found',
        ):
            self.assertIn(expected, out)

    def test_verbosity_low_levels(self):
        s = io.StringIO()
        self._r.to(s)
        self._r.report([''], [''], [''], [''], [], [], 0, 0, 0, 0, 0, 0, 1, False)
        self.assertIn('All files were found', s.getvalue())


class TestArchives(ut.TestCase):
    def setUp(self):
        self._dir = tempfile.mkdtemp()
        self._dirp = Path(self._dir)

    def tearDown(self):
        rmtree(self._dir)

    def test_ar_constants(self):
        self.assertEqual(archives.AR_MAG, b'!<arch>\n')
        self.assertEqual(archives.AR_NAME_MAX, 16)
        self.assertIn(b'/', archives.AR_SKIP)
        self.assertIn(b'//', archives.AR_SKIP)
        self.assertIn(None, archives.AR_SKIP)

    def test_purge_tar(self):
        p = self._dirp / 'a.tar'
        with tarfile.open(p, 'w') as t:
            for name in ('a.txt', 'b.txt'):
                data = b'hello'
                info = tarfile.TarInfo(name)
                info.size = len(data)
                t.addfile(info, io.BytesIO(data))
        with tarfile.open(p) as t:
            archives.purge_tar(t)
        with tarfile.open(p) as t:
            for m in t.getmembers():
                self.assertEqual(m.size, 0)

    def test_purge_tar_unnamed(self):
        with self.assertRaises(NotImplementedError):
            archives.purge_tar(tarfile.open(fileobj=io.BytesIO(), mode='w'))  # ruff: ignore[open-file-without-context-manager]


class TestCheckArchives(ut.TestCase):
    """Tests for check() with archive recursion."""

    def setUp(self):
        self._dir = tempfile.mkdtemp()
        self._dirp = Path(self._dir)

    def tearDown(self):
        rmtree(self._dir)

    def _make_zip(self, name, contents):
        p = self._dirp / name
        with zipfile.ZipFile(p, 'w') as z:
            for fn, data in contents.items():
                z.writestr(fn, data)
        return p

    def test_zip_recursion_finds_nonempty(self):
        p = self._make_zip('a.zip', {'x.txt': 'nonempty', 'y.txt': ''})
        rc = c.check([p], recurse_into=c.constants.RecurseInto.ZIP, verbosity=0)
        self.assertEqual(rc, 1)

    def test_zip_recursion_all_empty(self):
        p = self._make_zip('b.zip', {'x.txt': '', 'y.txt': ''})
        rc = c.check([p], recurse_into=c.constants.RecurseInto.ZIP, verbosity=0)
        self.assertEqual(rc, 0)

    def test_zip_no_recursion_treats_as_file(self):
        p = self._make_zip('c.zip', {'x.txt': ''})
        rc = c.check([p], verbosity=0)
        self.assertEqual(rc, 1)

    def test_zip_clear(self):
        p = self._make_zip('d.zip', {'x.txt': 'nonempty'})
        rc = c.check(
            [p], recurse_into=c.constants.RecurseInto.ZIP, clear=True, verbosity=0
        )
        self.assertEqual(rc, 1)
        with zipfile.ZipFile(p) as z:
            self.assertEqual(z.read('x.txt'), b'')

    def test_tar_recursion(self):
        p = self._dirp / 'e.tar'
        with tarfile.open(p, 'w') as t:
            for name, data in (('a.txt', b'x'), ('b.txt', b'')):
                info = tarfile.TarInfo(name)
                info.size = len(data)
                t.addfile(info, io.BytesIO(data))
        rc = c.check([p], recurse_into=c.constants.RecurseInto.TAR, verbosity=0)
        self.assertEqual(rc, 1)

    def test_tar_all_empty(self):
        p = self._dirp / 'f.tar'
        with tarfile.open(p, 'w') as t:
            info = tarfile.TarInfo('a.txt')
            info.size = 0
            t.addfile(info, io.BytesIO(b''))
        rc = c.check([p], recurse_into=c.constants.RecurseInto.TAR, verbosity=0)
        self.assertEqual(rc, 0)

    def test_clear_tar(self):
        p = self._dirp / 'g.tar'
        with tarfile.open(p, 'w') as t:
            data = b'stuff'
            info = tarfile.TarInfo('a.txt')
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
        c.check([p], recurse_into=c.constants.RecurseInto.TAR, clear=True, verbosity=0)
        with tarfile.open(p) as t:
            self.assertEqual(t.getmembers()[0].size, 0)


class TestCheckMore(ut.TestCase):
    def setUp(self):
        self._dir = tempfile.mkdtemp()
        self._dirp = Path(self._dir)

    def tearDown(self):
        rmtree(self._dir)

    def test_empty_list_returns_zero(self):
        self.assertEqual(c.check(()), 0)

    def test_may_not_exist(self):
        missing = str(self._dirp / 'nope')
        self.assertEqual(c.check([missing], verbosity=0), 4)
        self.assertEqual(c.check([missing], may_not_exist=True, verbosity=0), 0)

    def test_directory_recursion(self):
        (self._dirp / 'a.txt').write_bytes(b'')
        sub = self._dirp / 'sub'
        sub.mkdir()
        (sub / 'b.txt').write_bytes(b'nonempty')
        rc = c.check([self._dirp], verbosity=0)
        self.assertEqual(rc, 1)

    def test_directory_all_empty(self):
        (self._dirp / 'a.txt').write_bytes(b'')
        rc = c.check([self._dirp], verbosity=0)
        self.assertEqual(rc, 0)

    def test_negative_fd(self):
        rc = c.check([-1], verbosity=0)
        self.assertIsInstance(rc, int)

    def test_io_error_on_directory_fd(self):
        with tempfile.TemporaryDirectory() as d:
            try:
                fd = os.open(d, os.O_RDONLY)
            except OSError:
                self.skipTest('cannot open directory fd')
            try:
                rc = c.check([fd], verbosity=0)
                self.assertIsInstance(rc, int)
            finally:
                os.close(fd)

    def test_glob_bytes(self):
        (self._dirp / 'x.txt').write_bytes(b'')
        pat = str(self._dirp / '*.txt').encode()
        self.assertEqual(c.check((), (pat,), verbosity=0), 0)

    def test_clear_directory(self):
        a = self._dirp / 'a.txt'
        b = self._dirp / 'b.txt'
        a.write_bytes(b'123')
        b.write_bytes(b'456')
        c.check([self._dirp], clear=True, verbosity=0)
        self.assertEqual(a.read_bytes(), b'')
        self.assertEqual(b.read_bytes(), b'')


class TestMainMore(ut.TestCase):
    def setUp(self):
        self._dir = tempfile.mkdtemp()
        self._dirp = Path(self._dir)

    def tearDown(self):
        rmtree(self._dir)

    def test_version(self):
        s = io.StringIO()
        with self.assertRaises(SystemExit) as e, redirect_stdout(s):
            _p.parse_args(('--version',))
        self.assertEqual(e.exception.code, 0)
        self.assertEqual(s.getvalue().strip(), 'check-empty v' + c.__version__)

    def test_no_args(self):
        with self.assertRaises(SystemExit) as e, redirect_stdout(io.StringIO()):
            _p.parse_args(())
        self.assertNotEqual(e.exception.code, 0)

    def test_out_file(self):
        out = self._dirp / 'report.txt'
        p = self._dirp / 'f.txt'
        p.write_bytes(b'x')
        rc = main(('--out', str(out), str(p)))
        self.assertEqual(rc, 1)
        self.assertIn('offending', out.read_text())

    def test_archive_flags_combine(self):
        n = _p.parse_args(('-z', '-t', '-r', '-a', '-7', '-l', '-A', 'f'))
        self.assertTrue(n.zip and n.tar and n.rar and n.ar and n.z7 and n.lzh and n.ace)

    def test_quiet_verbose_interaction(self):
        n = _p.parse_args(('-QQ', '-VVV', 'f'))
        self.assertEqual(n.quiet, 2)
        self.assertEqual(n.verbose, 3)

    def test_main_negative_quiet_clamped(self):
        p = self._dirp / 'f.txt'
        p.write_bytes(b'x')
        rc = main(('-QQQQQ', str(p)))
        self.assertEqual(rc, 1)


class TestAbcdef(ut.TestCase):
    def test_abstract(self):
        with self.assertRaises(TypeError):
            c.reporter.abcdef.ReporterABC()  # ty: ignore[abstract-class-instantiation]

    def test_to_returns_previous(self):
        r = c.reporter.dct.DictReporter()
        a, b = {}, {}
        self.assertIsNone(r.to(a))
        self.assertIs(r.to(b), a)

    def test_reset_out_default(self):
        r = c.reporter.dct.DictReporter()
        r.to({})
        r.reset_out()
        self.assertIsNone(r.o)
