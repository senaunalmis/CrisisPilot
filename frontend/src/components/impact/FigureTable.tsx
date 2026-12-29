interface FigureTableProps {
  /** The first one names the rows */
  columns: string[]
  rows: { id: string; name: string; figures: (string | number)[] }[]
}

export const FigureTable = ({ columns: [nameColumn, ...figureColumns], rows }: FigureTableProps) => (
  <table className="w-full text-sm text-on-surface">
    <thead>
      <tr className="text-[11px] text-on-surface-variant">
        <th scope="col" className="text-left font-normal">
          {nameColumn}
        </th>
        {figureColumns.map((column) => (
          <th key={column} scope="col" className="text-right font-normal">
            {column}
          </th>
        ))}
      </tr>
    </thead>
    <tbody>
      {rows.map(({ id, name, figures }) => (
        <tr key={id} className="border-t border-outline-variant">
          <th scope="row" className="text-left font-normal py-1">
            {name}
          </th>
          {figures.map((figure, index) => (
            <td key={figureColumns[index]} className="text-right tabular-nums">
              {figure}
            </td>
          ))}
        </tr>
      ))}
    </tbody>
  </table>
)
