"""Lazy Prolog integration with no arbitrary text query interface."""

from pathlib import Path
from threading import RLock
from threading import BoundedSemaphore
from threading import current_thread, main_thread
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
import json
import sys
import hashlib

_lock = RLock()
_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="prolog")
_capacity = BoundedSemaphore(16)
_shared_engine = None
_loaded_root = None
_loaded_fingerprint = None


class PrologUnavailableError(RuntimeError):
    """SWI-Prolog or its Python bridge cannot be initialized."""


class PrologExecutionError(RuntimeError):
    """Safe error without the query or patient data in its message."""


class PrologInputError(ValueError):
    pass


class PrologBusyError(PrologUnavailableError):
    pass


class PrologService:
    def __init__(self, knowledge_dir):
        self.knowledge_dir = Path(knowledge_dir).resolve()
        self._engine = None
        self._runtime_error = None
        # SWI's main native engine must belong to the Python main thread.
        # An absent runtime remains a service error; Flask pages still start.
        with _lock:
            try:
                if current_thread() is not main_thread() and "pyswip" not in sys.modules:
                    raise RuntimeError("Initialize PrologService in the main thread first")
                from pyswip import Prolog  # noqa: F401
            except Exception as error:
                self._runtime_error = error

    def _get_engine(self):
        # Kept for trusted local tests. Public operations always use the worker.
        with _lock:
            return self._initialize_engine()

    def _initialize_engine(self):
        global _shared_engine, _loaded_root, _loaded_fingerprint
        if self._engine is None:
            try:
                paths = [self.knowledge_dir / name for name in
                         ("facts.pl", "rules.pl", "frames.pl", "inference.pl", "inference_context.pl", "semantic_network.pl", "api_bridge.pl")]
                for path in paths:
                    if not path.is_file():
                        raise FileNotFoundError(path)
                if self._runtime_error is not None:
                    raise self._runtime_error
                if _loaded_root is not None and _loaded_root != self.knowledge_dir:
                    raise RuntimeError("One knowledge root per process")
                if _shared_engine is None:
                    from pyswip import Prolog

                    engine = Prolog()
                    digest = hashlib.sha256()
                    for source in sorted(self.knowledge_dir.glob("*.pl")):
                        digest.update(source.name.encode("utf-8") + b"\0" + source.read_bytes())
                    for path in [*paths[:3], paths[-1]]:
                        codes = [ord(c) for c in path.as_posix()]
                        list(engine.query("atom_codes(Path,%p),consult(Path)", codes, maxresult=1))
                    _shared_engine, _loaded_root = engine, self.knowledge_dir
                    _loaded_fingerprint = digest.hexdigest()
                self._engine = _shared_engine
            except Exception as error:
                raise PrologUnavailableError(
                    "Не удалось подключить SWI-Prolog. Проверьте установку и переменные окружения."
                ) from error
        return self._engine

    def check_connection(self):
        return self.request("ping") is True

    def knowledge_fingerprint(self):
        self.check_connection()
        with _lock:
            return _loaded_fingerprint

    def request(self, operation, case=None):
        if not isinstance(operation, str) or operation not in {"ping", "diseases", "symptoms", "tests", "conditions", "validate", "diagnose", "questions", "ui_reference", "explanation_reference", "explanation_components", "semantic_network"}:
            raise ValueError("Unsupported Prolog operation")
        payload = {"operation": operation}
        if case is not None:
            payload["case"] = case
        try:
            encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        except (ValueError, TypeError, RecursionError):
            raise PrologInputError("Ожидаются конечные JSON-данные допустимой вложенности.") from None
        if len(encoded) > 65536:
            raise PrologInputError("Слишком большой объём данных обследования.")
        if not _capacity.acquire(blocking=False):
            raise PrologBusyError("Очередь запросов Prolog заполнена.")
        try:
            future = _worker.submit(self._request_serialized, encoded)
        except Exception:
            _capacity.release()
            raise
        future.add_done_callback(lambda _: _capacity.release())
        try:
            return future.result(timeout=30)
        except FutureTimeout:
            future.cancel()
            raise PrologBusyError("Превышено время ожидания Prolog.") from None

    def _request_serialized(self, encoded):
        with _lock:
            query = None
            try:
                engine = self._get_engine()
                # Only integer code points enter the query formatter. Never strings.
                query = engine.query("api_bridge_request(%p, Reply)", [ord(c) for c in encoded], maxresult=1)
                rows = list(query)
                if len(rows) != 1:
                    raise PrologExecutionError("Prolog не вернул результат.")
                reply = rows[0]["Reply"]
                if isinstance(reply, bytes):
                    reply = reply.decode("utf-8")
                envelope = json.loads(reply)
                if envelope.get("ok") is not True:
                    if envelope.get("error") == "invalid_input":
                        raise PrologInputError("Данные не соответствуют справочникам или контракту Prolog.")
                    raise PrologExecutionError("Ошибка выполнения логического вывода.")
                return envelope["data"]
            except (PrologInputError, PrologExecutionError, PrologUnavailableError):
                raise
            except Exception:
                # PySWIP exceptions may contain the entire query. Do not expose/log them.
                raise PrologExecutionError("Не удалось обработать ответ Prolog.") from None
            finally:
                if query is not None:
                    query.close()
                # PySWIP attaches a native engine but has no corresponding wrapper
                # for destruction. Release the worker engine after the closed query.
                from ctypes import c_int
                core = sys.modules.get("pyswip.core")
                if core is not None and hasattr(core, "PL_thread_self") and core.PL_thread_self() > 1:
                    destroy = core._lib.PL_thread_destroy_engine
                    destroy.argtypes = []
                    destroy.restype = c_int
                    destroy()
