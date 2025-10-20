import sys
from pathlib import Path

import rich_click as click
from rich.console import Console
from rich.table import Table

from .exceptions import CoverageProcessingError
from .models import BaseCoverageClass
from .process import process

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


@cli.command("process")
@click.argument("dataset", type=click.Path(dir_okay=False, resolve_path=True))
@click.argument("coverage")
@click.option(
    "--output",
    "-o",
    default="output",
    help="Output directory",
    type=click.Path(file_okay=False, dir_okay=True, writable=True, resolve_path=True),
)
def process_dataset(dataset: str, coverage: str, output: str):
    if coverage not in BaseCoverageClass.get_registry().keys():
        console.print(
            f"[red]Error[/red]: [bold]{coverage}[/bold] is not a valid coverage."
        )
        _list_coverages()
        return

    console.print(
        f"Processing [bold magenta]{coverage}[/bold magenta] with [bold magenta]{dataset}[/bold magenta]..."
    )
    output_path = Path(output)

    if not output_path.exists():
        output_path.mkdir(parents=True)

    try:
        path = process(coverage, Path(dataset), output_path)
    except CoverageProcessingError as e:
        console.print(f"[red]Error[/red]: {e}")
        sys.exit(-1)

    console.print("[green]✓[/green] Done!")

    # Print the full path to stdout so it can be piped to other commands.
    print(str(path.resolve()), end="")
