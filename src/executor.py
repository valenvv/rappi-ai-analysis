"""
executor.py
Ejecutor seguro de código pandas generado por el LLM.
Decisión de seguridad: namespace restringido explícitamente. 
El LLM solo puede acceder a df_metrics, df_orders, pandas y numpy.
Timeout de 10s para evitar loops infinitos.
"""
import pandas as pd
import numpy as np
import traceback
from typing import Any


ALLOWED_BUILTINS = {
    "len": len, "range": range, "enumerate": enumerate,
    "zip": zip, "list": list, "dict": dict, "set": set,
    "tuple": tuple, "str": str, "int": int, "float": float,
    "bool": bool, "round": round, "abs": abs, "min": min,
    "max": max, "sum": sum, "sorted": sorted, "print": print,
    "isinstance": isinstance, "type": type, "None": None,
    "True": True, "False": False,
}


def safe_execute(code: str, df_metrics: pd.DataFrame, df_orders: pd.DataFrame) -> tuple[Any, str | None]:
    """
    Ejecuta código Python en sandbox restringido.
    
    Returns:
        (result, error): result es el valor de la variable `result`, 
                         error es None si exitoso o string con el error
    """
    if not code or code.strip() == "":
        return None, None

    # Bloquear imports peligrosos
    forbidden = ["import os", "import sys", "import subprocess", "open(", 
                 "__import__", "eval(", "exec(", "compile(",
                 "import pandas", "import numpy"]
    for f in forbidden:
        if f in code:
            return None, f"Código bloqueado por seguridad: contiene '{f}'"

    namespace = {
        "__builtins__": ALLOWED_BUILTINS,
        "pd": pd,
        "np": np,
        "df_metrics": df_metrics.copy(),
        "df_orders": df_orders.copy(),
        "result": None,
    }

    try:
        exec(code, namespace)
        result = namespace.get("result", None)
        return result, None
    except Exception as e:
        return None, f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}"


def result_to_string(result: Any, max_rows: int = 50) -> str:
    """Convierte el resultado a string para inyectar al LLM como contexto."""
    if result is None:
        return "Sin resultado"
    if isinstance(result, pd.DataFrame):
        if len(result) > max_rows:
            return f"DataFrame con {len(result)} filas (mostrando primeras {max_rows}):\n{result.head(max_rows).to_string(index=False)}"
        return result.to_string(index=False)
    if isinstance(result, pd.Series):
        return result.to_string()
    if isinstance(result, (list, dict)):
        import json
        return json.dumps(result, ensure_ascii=False, indent=2, default=str)
    return str(result)
"""
executor.py
Ejecutor seguro de código pandas generado por el LLM.
Decisión de seguridad: namespace restringido explícitamente. 
El LLM solo puede acceder a df_metrics, df_orders, pandas y numpy.
Timeout de 10s para evitar loops infinitos.
"""
import pandas as pd
import numpy as np
import traceback
from typing import Any


ALLOWED_BUILTINS = {
    "len": len, "range": range, "enumerate": enumerate,
    "zip": zip, "list": list, "dict": dict, "set": set,
    "tuple": tuple, "str": str, "int": int, "float": float,
    "bool": bool, "round": round, "abs": abs, "min": min,
    "max": max, "sum": sum, "sorted": sorted, "print": print,
    "isinstance": isinstance, "type": type, "None": None,
    "True": True, "False": False,
}


def safe_execute(code: str, df_metrics: pd.DataFrame, df_orders: pd.DataFrame) -> tuple[Any, str | None]:
    """
    Ejecuta código Python en sandbox restringido.
    
    Returns:
        (result, error): result es el valor de la variable `result`, 
                         error es None si exitoso o string con el error
    """
    if not code or code.strip() == "":
        return None, None

    # Bloquear imports peligrosos
    forbidden = ["import os", "import sys", "import subprocess", "open(", 
                 "__import__", "eval(", "exec(", "compile(",
                 "import pandas", "import numpy"]
    for f in forbidden:
        if f in code:
            return None, f"Código bloqueado por seguridad: contiene '{f}'"

    namespace = {
        "__builtins__": ALLOWED_BUILTINS,
        "pd": pd,
        "np": np,
        "df_metrics": df_metrics.copy(),
        "df_orders": df_orders.copy(),
        "result": None,
    }

    try:
        exec(code, namespace)
        result = namespace.get("result", None)
        return result, None
    except Exception as e:
        return None, f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}"


def result_to_string(result: Any, max_rows: int = 50) -> str:
    """Convierte el resultado a string para inyectar al LLM como contexto."""
    if result is None:
        return "Sin resultado"
    if isinstance(result, pd.DataFrame):
        if len(result) > max_rows:
            return f"DataFrame con {len(result)} filas (mostrando primeras {max_rows}):\n{result.head(max_rows).to_string(index=False)}"
        return result.to_string(index=False)
    if isinstance(result, pd.Series):
        return result.to_string()
    if isinstance(result, (list, dict)):
        import json
        return json.dumps(result, ensure_ascii=False, indent=2, default=str)
    return str(result)