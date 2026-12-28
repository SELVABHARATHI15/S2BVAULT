"""Bulk import service for CSV/Excel command imports with duplicate checking."""

from dataclasses import dataclass
from io import BytesIO
from typing import Any

import pandas as pd


@dataclass
class ImportResult:
    command: str
    type: str
    description: str
    is_duplicate: bool
    error: str = ""


def parse_import_file(
    file_bytes: bytes, filename: str, existing_commands: list[dict[str, Any]]
) -> list[ImportResult]:
    """Parse CSV or Excel file and check for duplicates.
    
    Expected columns: command, type, description
    """
    results: list[ImportResult] = []
    
    try:
        # Determine file type and parse accordingly
        if filename.lower().endswith(".csv"):
            df = pd.read_csv(BytesIO(file_bytes))
        elif filename.lower().endswith((".xlsx", ".xls")):
            df = pd.read_excel(BytesIO(file_bytes))
        else:
            return [ImportResult("", "", "", False, "Unsupported file format")]
        
        # Normalize column names (case-insensitive)
        df.columns = df.columns.str.lower().str.strip()
        
        # Validate required columns
        required_cols = {"command", "type", "description"}
        missing_cols = required_cols - set(df.columns)
        if missing_cols:
            return [ImportResult("", "", "", False, f"Missing columns: {', '.join(missing_cols)}")]
        
        # Create set of existing commands for duplicate checking
        existing_set = {cmd.get("command", "").lower().strip() for cmd in existing_commands}
        
        # Process each row
        for idx, row in df.iterrows():
            command = str(row.get("command", "")).strip()
            cmd_type = str(row.get("type", "")).strip().lower()
            description = str(row.get("description", "")).strip()
            
            # Validate command
            if not command:
                results.append(ImportResult("", "", "", False, f"Row {idx + 1}: Empty command"))
                continue
            
            # Validate type - accept any non-empty type
            if not cmd_type:
                results.append(ImportResult(command, cmd_type, description, False, f"Row {idx + 1}: Empty type"))
                continue
            
            # Check for duplicate
            is_duplicate = command.lower() in existing_set
            
            results.append(ImportResult(command, cmd_type, description, is_duplicate))
            
    except pd.errors.EmptyDataError:
        return [ImportResult("", "", "", False, "File is empty")]
    except Exception as exc:
        return [ImportResult("", "", "", False, f"Parse error: {exc}")]
    
    return results


def filter_import_results(
    results: list[ImportResult], skip_duplicates: bool = True
) -> tuple[list[dict[str, str]], list[str]]:
    """Filter import results into valid commands and errors.
    
    Returns:
        tuple of (valid_commands, error_messages)
    """
    valid_commands: list[dict[str, str]] = []
    errors: list[str] = []
    
    for result in results:
        if result.error:
            errors.append(result.error)
        elif result.is_duplicate and skip_duplicates:
            continue
        elif result.command and result.type:
            valid_commands.append({
                "command": result.command,
                "type": result.type,
                "description": result.description,
            })
    
    return valid_commands, errors
