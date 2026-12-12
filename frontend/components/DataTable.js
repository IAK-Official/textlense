// A simple table. With "hiddenTitle" it can be opened and closed, e.g. below a chart.
export default function DataTable({ headers, rows, hiddenTitle }) {
  const table = (
    <div className="max-h-96 overflow-auto">
      <table className="w-full text-left text-sm">
        <thead className="sticky top-0 bg-sky-wash">
          <tr>
            {headers.map((header) => (
              <th key={header} className="px-3 py-2 font-semibold whitespace-nowrap">{header}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr key={rowIndex} className="border-b border-line align-top">
              {row.map((cell, cellIndex) => (
                <td key={cellIndex} className="max-w-md px-3 py-2 break-words tabular-nums">{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
  if (!hiddenTitle) return table;
  return (
    <details className="mt-3">
      <summary className="cursor-pointer text-sm font-semibold text-ocean">{hiddenTitle}</summary>
      <div className="mt-2">{table}</div>
    </details>
  );
}
