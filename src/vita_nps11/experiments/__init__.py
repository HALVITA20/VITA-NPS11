"""Reproducible research experiments for VITA-NPS11."""

__all__ = ["run_exp001"]


def run_exp001(*args, **kwargs):
    from vita_nps11.experiments.run_exp001 import run_exp001 as _run
    return _run(*args, **kwargs)
