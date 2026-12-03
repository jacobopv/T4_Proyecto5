import datetime as dt
import threading

from app.schemas.receipt import ReceiptCreate, ReceiptOut


class ReceiptStore:
    def __init__(self) -> None:
        self._items: list[ReceiptOut] = []
        self._next_id = 1
        self._lock = threading.Lock()  # FastAPI atiende peticiones en varios hilos

    def add(self, data: ReceiptCreate) -> ReceiptOut:
        """Guarda un recibo validado y lo devuelve con su id."""
        with self._lock:
            item = ReceiptOut(
                id=self._next_id,
                created_at=dt.datetime.now(dt.timezone.utc),
                merchant=data.merchant,
                date=data.date,
                total_amount=round(data.total_amount, 2),
            )
            self._items.append(item)
            self._next_id += 1
            return item

    def get_all(self) -> list[ReceiptOut]:
        """Todos los recibos, el más reciente primero."""
        with self._lock:
            return list(reversed(self._items))

    def total(self) -> float:
        """Monto acumulado de todos los recibos."""
        with self._lock:
            return round(sum(item.total_amount for item in self._items), 2)

    def clear(self) -> None:
        """Borra todo y reinicia los ids (se usa en las pruebas)."""
        with self._lock:
            self._items.clear()
            self._next_id = 1


store = ReceiptStore()  # instancia única que usan los endpoints