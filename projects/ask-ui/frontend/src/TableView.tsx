// A table of rows the agent has looked up. It knows nothing about A2UI, so it can be tested
// on its own. A missing cell is drawn empty. The page scrolls the table sideways when it is
// wider than the chat, so a wide table never pushes the layout.
export type Column = {key: string; label?: string};
export type Cells = Record<string, string | number>;

type TableViewProps = {title?: string; columns: Column[]; rows: Cells[]};

export function TableView({title, columns, rows}: TableViewProps) {
  const label = title ? `Table: ${title}` : 'Table';
  return (
    <figure className="widget-table">
      {title ? <figcaption>{title}</figcaption> : null}
      <div className="widget-table-scroll">
        <table aria-label={label}>
          <thead>
            <tr>
              {columns.map((c) => (
                <th scope="col" key={c.key}>
                  {c.label ?? c.key}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={i}>
                {columns.map((c) => (
                  <td key={c.key}>{row[c.key] ?? ''}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </figure>
  );
}
