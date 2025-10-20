import rich_click as click
from rich.console import Console
from rich.table import Table

from .models import BaseCoverageClass

console = Console(stderr=True)


@click.group()
@click.rich_config(
    help_config=click.RichHelpConfiguration(text_markup="markdown", width=79)
)
def cli():
    pass


@cli.command("coverages")
def list_coverages_cmd():
    _list_coverages()


def _list_coverages():
    table = Table()
    table.add_column("Available coverages")

    for key in BaseCoverageClass.get_registry().keys():
        table.add_row(key)

    console.print(table)
