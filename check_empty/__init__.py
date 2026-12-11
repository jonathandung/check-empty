# Copyright © 2026 Jonathan Dung. All rights reserved.
# SPDX-License-Identifier: MIT
"""Utility to check the emptiness of files.

Pre-commit hook, command-line tool and GitHub Action all-in-one.
"""

from __future__ import annotations

from check_empty import constants, reporter

__all__ = ('Handler', 'check', 'default_reporter')
__version__ = '4.2.0'
"""The version of the package."""
default_reporter: reporter.Reporter = reporter.Reporter()
"""The default reporter used by :func:`check`."""
TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from types import TracebackType
    from typing import Any, Self, SupportsIndex

    from _typeshed import FileDescriptorOrPath


class Handler:
    """Used to handle errors when opening a file."""

    __slots__ = 'a', 'c', 'f', 'j', 'v'
    a: int | str
    """The file descriptor or string path to the file being handled."""
    c: bool
    """Whether an I/O error was handled."""
    f: Callable[[OSError], object]
    """The function to call on the I/O error being handled."""
    j: Callable[[str], object]
    """The function to call when handling the case where the file is missing."""
    v: str | None
    """The cached value of :attr:`e`."""

    def __init__(self, *a: Any):  # ruff: ignore[any-type]
        """Initialize the handler."""
        self.j, self.f, self.a = a
        self.v = None

    def __enter__(self) -> Self:
        """Enter the handler context.

        Returns:
            The handler itself.
        """
        self.c = False
        return self

    def o(self) -> None:
        """Clear the file immediately."""
        with self, open(self.a, 'wb'):
            ...

    @property
    def e(self, s: str = 'invalid fd (negative): %d', t: str = 'fd: %d') -> str:  # ruff: ignore[property-with-parameters]
        """The file path itself, or the file descriptor coerced to a string."""
        r = self.v
        if r is None:
            a = self.a
            self.v = r = (t, s)[a < 0] % a if isinstance(a, int) else a
        return r

    def __exit__(
        self,
        t: type[BaseException] | None,
        v: BaseException | None,
        _: TracebackType | None,
        /,
    ) -> bool:
        """Exit the handler context.

        Args:
          t: The exception type if an exception occurred; ``None`` otherwise.
          v: The exception if any.
          _: The traceback.

        Returns:
          Whether there was an exception that is to be suppressed.
        """
        if t is None or not isinstance(v, OSError):
            return False
        self.j(self.e) if v.errno == constants.ENOENT else self.f(v)
        self.c = True
        return True


def check(
    files: Iterable[FileDescriptorOrPath],
    globs: Iterable[bytes | str] = (),
    *,
    clear: bool = False,
    may_not_exist: bool = False,
    verbosity: SupportsIndex = 2,
    recurse_into: SupportsIndex = constants.RecurseInto.NONE,
    reporter: reporter.abcdef.ReporterABC = default_reporter,
) -> int:
    # ruff: ignore[undocumented-raised-exception]
    r"""Check the emptiness of files, recursing into directories if passed.

    If using a custom reporter and you want to use all the information that can be
    gathered during the check, remember to pass a ``verbosity`` greater than or equal
    to 5, since some parameters to :meth:`~check_empty.reporter.Reporter.report` will
    take values of ``None`` otherwise.

    Args:
      files:
        an iterable of file descriptors or paths representing the files and
        directories to check; directory descriptors (\*nix) are not supported.
      globs:
        an iterable of :class:`bytes` or :class:`str` glob patterns to match files to
        check.
      clear:
        if ``True``, clear the contents of non-empty files; directories, notably,
        are not purged, but all files within should become empty.
      may_not_exist: if ``True``, do not treat absent files or directories as errors.
      verbosity: how much detail the program should print to stdout.
      recurse_into:
        a bitwise or of flags indicating which types of archives to
        recurse into; by default, all archives are treated as regular files.
      reporter:
        The reporter to use for reporting the results. All output of this
        function is produced by the reporter.

    Returns:
      The integer exit code calculated by the reporter.

    """
    from contextlib import suppress
    from glob import iglob
    from os import fsdecode, scandir, stat

    files = list(files)
    e = files.extend
    for i in globs:
        e(iglob(i, recursive=True))  # ty: ignore[invalid-argument-type]
    if not files:
        return 0
    k, j, t, n, o = [0] * 5, [], 0, len(files), files.pop
    u, e, _ = j.extend, j.pop, lambda v: lambda _, k=k: k.__setitem__(v, k[v] + 1)
    verbosity, recurse_into = (type(x).__index__(x) for x in (verbosity, recurse_into))
    if verbosity > 4:
        b = ['']
        f = b.append
    else:
        b, f = None, _(0)
    if verbosity > 3:
        v, ra = [''], ['']
        x, aa = v.append, ra.append
    else:
        v = ra = None
        x = aa = lambda _: None
    if verbosity > 2:
        z, w = [''], []
        i = z.append, w.append
    else:
        z = w = None
        i = _(1), _(2)
    if verbosity > 1:
        r = []
        g = r.append
    else:
        r, g = None, _(3)
    zp, tr, rr, z7, ar, lh, ac = map(recurse_into.__and__, constants.ARCHIVE_FORMATS)
    an = bool(recurse_into)
    if an:
        from check_empty import archives as av
    md = 'a' if clear else 'r'
    if TYPE_CHECKING:
        import tarfile as tr
        import zipfile as zp

        import acefile as ac
        import arpy as ar
        import lhafile as lh
        import py7zr as z7
        import rarfile as rr
    else:
        if tr:
            import tarfile as tr
        if zp:
            import zipfile as zp
        if ac:
            import acefile as ac
        if ar:
            import arpy as ar
        if lh:
            import lhafile as lh
        if z7:
            import py7zr as z7
        if rr:
            import rarfile as rr

    def ha(a: str) -> bool:

        def c() -> None:
            nonlocal t
            g(q)
            t += s

        def e() -> None:
            c() if s else f(a)

        def w() -> None:
            if s:
                if clear:
                    raise NotImplementedError(m)
                c()
            else:
                f(a)

        def v(f: Callable[[str], Any], e: type[BaseException]) -> bool:
            nonlocal d
            with suppress(e):
                d = f(a)
                return True
            return False

        if tr and v(tr.open, tr.TarError):
            aa(a)
            for r in d.getmembers():  # ruff: ignore[undefined-local]
                a, s = q = r.name, r.size
                e()
            av.purge_tar(d) if clear else d.close()
        elif zp and zp.is_zipfile(a):
            with zp.ZipFile(a, md) as d:
                aa(a)
                for r in d.infolist():
                    a, s = q = r.filename, r.file_size
                    if s:
                        c()
                        if clear:
                            av.clear_file_in_zip(d, r)
                    else:
                        f(a)
        elif z7 and z7.is_7zfile(a):
            with z7.SevenZipFile(a) as d:
                aa(a)
                for r in d.files:
                    a, s = q = r.filename, r.origin.stat().st_size
                    e()
                if clear:
                    av.purge_7z(d)
        elif rr and rr.is_rarfile(a):
            m = 'Cannot clear files in RAR archives'
            with rr.RarFile(a) as d:
                aa(a)
                for r in d.infolist():
                    a, s = q = r.filename, r.file_size
                    w()
        elif ar and v(ar.Archive, ar.ArchiveFormatError):
            aa(a)
            for r in d.infolist():
                a, s = q = r.name, r.size
                e()
            if clear:
                av.purge_ar(d)
        elif ac and v(ac.open, ac.AceError):
            aa(a)
            for r in filter(ac.AceMember.is_reg, d):
                a, s = q = r.filename, r.size
                w()
        elif lh:
            try:
                d = lh.LhaFile(a)
            except (RuntimeError, lh.BadLhafile):
                return False
            m = 'Cannot clear files in LHA archives'
            aa(a)
            for r in d.filelist:
                a, s = q = r.filename, r.file_size
                w()
        else:
            return False
        return True

    def hb(a: str) -> bool:
        try:
            return an and ha(a)
        except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]
            i[1](e)
            return True

    while files:
        a, q = o(), None
        m = isinstance(a, int)
        if not m:
            a = fsdecode(a)
        with Handler(*i, a) as h:
            q = stat(a)  # ruff: ignore[os-stat]
        if q is None:
            continue
        c = h.e
        if q.st_mode & constants.TYPE_MASK == constants.S_IFDIR:
            if m:
                raise constants.DIRFD_UNSUPPORTED
            with h:
                u(scandir(c))
                x(c)
            continue
        if isinstance(a, str) and hb(a):
            continue
        s = q.st_size
        if not s:
            f(c)
            continue
        g((c, s))
        t += s
        if clear:
            h.o()
    del o, files
    while j:
        m = e()
        a = m.path
        if m.is_dir():
            with Handler(*i, a):
                u(scandir(a))
                x(a)
            continue
        if hb(a):
            continue
        n += 1
        s = m.stat().st_size
        if not s:
            f(a)
            continue
        g((a, s))
        t += s
        if clear:
            Handler(*i, a).o()
    x, d, y, p = (
        k[1] if z is None else len(z) - 1,
        k[2] if w is None else len(w),
        k[3] if r is None else len(r),
        k[0] if b is None else len(b) - 1,
    )
    reporter.report(z, v, b, ra, r, w, x, y, d, p, n, t, verbosity, clear)
    reporter.reset_out()
    return reporter.calculate_result(*map(bool, (y, x and not may_not_exist, d)))
