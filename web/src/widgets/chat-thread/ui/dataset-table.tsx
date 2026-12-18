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
    <section className="min-w-0 space-y-3">
      <Table aria-label="Данные CSV">
        <TableHeader>
          <TableRow>
            {columns.map((column) => (
              <TableHead key={column.name} scope="col">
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
                      column.kind === "number" ? "tabular-nums" : undefined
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
