import { useState } from "react";
import type { Cell, DatasetColumn } from "../../../entities/data-explorer";
import {
  Button,
  Table,
  TableHeader,
  TableHead,
  TableBody,
  TableCell,
  TableRow,
} from "../../../shared/ui";

const PAGE_SIZE = 100;

export function DatasetTable({
  columns,
  rows,
}: {
  columns: DatasetColumn[];
  rows: Cell[][];
}) {
  const [page, setPage] = useState(0);
  const pages = Math.ceil(rows.length / PAGE_SIZE);
  const currentPage = Math.min(page, Math.max(0, pages - 1));
  const start = currentPage * PAGE_SIZE;
  return (
    <section className="flex min-h-0 min-w-0 flex-1 flex-col gap-2">
      <div
        key={currentPage}
        role="region"
        aria-label="Область прокрутки таблицы"
        tabIndex={0}
        className="min-h-0 flex-1 overflow-auto overscroll-contain rounded-xl border bg-card focus-visible:outline-ring [&>[data-slot=table-container]]:overflow-visible"
      >
        <Table aria-label="Данные CSV">
          <TableHeader className="sticky top-0 z-10 bg-card">
            <TableRow>
              {columns.map((column) => (
                <TableHead
                  key={column.name}
                  scope="col"
                  className={
                    column.kind === "number" ? "text-right" : undefined
                  }
                >
                  {column.name}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.length ? (
              rows.slice(start, start + PAGE_SIZE).map((row, i) => (
                <TableRow key={start + i}>
                  {columns.map((column, j) => (
                    <TableCell
                      key={column.name}
                      className={
                        column.kind === "number"
                          ? "text-right tabular-nums"
                          : undefined
                      }
                    >
                      {row[j] ?? "—"}
                    </TableCell>
                  ))}
                </TableRow>
              ))
            ) : (
              <TableRow>
                <TableCell
                  colSpan={columns.length}
                  className="text-center text-muted-foreground"
                >
                  Нет строк для отображения.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>
      {pages > 1 && (
        <nav
          aria-label="Страницы таблицы"
          className="flex items-center justify-between gap-2"
        >
          <Button
            size="sm"
            variant="outline"
            disabled={!currentPage}
            onClick={() => setPage(currentPage - 1)}
          >
            Назад
          </Button>
          <span className="text-sm">
            {currentPage + 1} из {pages}
          </span>
          <Button
            size="sm"
            variant="outline"
            disabled={currentPage + 1 === pages}
            onClick={() => setPage(currentPage + 1)}
          >
            Далее
          </Button>
        </nav>
      )}
    </section>
  );
}
