from backend.pipeline.csv_processor import ProcessingReport

def generate_html_report(report: ProcessingReport) -> str:
    entities_html = "".join([f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in report.entities_found.items()])
    cols_html = ", ".join(report.columns_with_pii)
    
    html = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            table {{ border-collapse: collapse; width: 50%; margin-bottom: 20px; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
            th {{ background-color: #f2f2f2; }}
            .summary {{ background-color: #f9f9f9; padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
        </style>
    </head>
    <body>
        <h2>Sentinel-DS Processing Report</h2>
        <div class="summary">
            <p><strong>Input File:</strong> {report.input_file}</p>
            <p><strong>Output File:</strong> {report.output_file}</p>
            <p><strong>Total Rows:</strong> {report.total_rows}</p>
            <p><strong>Cells Scanned:</strong> {report.total_cells_scanned}</p>
            <p><strong>Cells Modified:</strong> {report.cells_modified}</p>
            <p><strong>Processing Time:</strong> {report.processing_time_seconds:.2f} seconds</p>
        </div>
        
        <h3>Entities Found</h3>
        <table>
            <tr><th>Entity Type</th><th>Count</th></tr>
            {entities_html}
        </table>
        
        <h3>Columns with PII</h3>
        <p>{cols_html}</p>
        
        <h3>Risk Summary</h3>
        <ul>
            <li>HIGH: {report.risk_summary.get('HIGH', 0)}</li>
            <li>MEDIUM: {report.risk_summary.get('MEDIUM', 0)}</li>
            <li>LOW: {report.risk_summary.get('LOW', 0)}</li>
        </ul>
    </body>
    </html>
    """
    return html
