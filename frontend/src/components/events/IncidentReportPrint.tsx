import { createPortal } from 'react-dom'
import type { ReportField } from '@/entities/types'
import { getReportLines, REPORT_TITLE } from '@/utils/formatIncidentReport'

/** The report on paper or as a PDF. It is hidden on the screen and replaces the whole page when printing. */
export const IncidentReportPrint = ({ fields }: { fields: ReportField[] }) =>
  createPortal(
    <article className="print-page">
      <h1>{REPORT_TITLE}</h1>
      <p>Prepared with CrisisPilot. Not sent. Check every field before use.</p>
      <table>
        <tbody>
          {getReportLines(fields).map(({ key, label, value }) => (
            <tr key={key}>
              <th scope="row">{label}</th>
              <td>{value}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </article>,
    document.body
  )
