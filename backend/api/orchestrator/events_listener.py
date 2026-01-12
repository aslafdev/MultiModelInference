import asyncio
from api.redis import aredis
from api.logger import logger
from shared.schemas.jobs import Event, event_adapter
from typing import Set
from contextlib import asynccontextmanager 

class EventBroker:
    def __init__(self):
        self.redis = aredis
        self.logger = logger
        self.queue_name = "queue:events"
        self.running = True
        self.listeners : Set[asyncio.Queue] = set()


    @asynccontextmanager
    async def session(self):
      
        queue = asyncio.Queue(maxsize=100)
        self.listeners.add(queue)
        logger.info(f"Nowy klient SSE. Aktywnych połączeń: {len(self.listeners)}")
        try:
            yield queue
        finally:
            self.listeners.remove(queue)
            logger.info(f"Klient rozłączony. Pozostało połączeń: {len(self.listeners)}")


    async def broadcast(self, event: Event):
        if not self.listeners:
            return

       
        sse_data = (
            f"event: {event.type}\n"
            f"data: {event.model_dump_json()}\n\n"
        )
        
        for queue in self.listeners:
            try:
                queue.put_nowait(sse_data)
            except asyncio.QueueFull:
                logger.warning("Kolejka klienta pełna - pomijam zdarzenie")

    async def run(self):
        self.logger.info(f"Procesor zdarzeń uruchomiony. Nasłuchiwanie na {self.queue_name}...")
        
        while self.running:
            try:
                result = await self.redis.blpop(self.queue_name, timeout=3)
                if result is None:
                    continue
                _, raw_data = result

                event : Event = event_adapter.validate_json(raw_data)
                await self.broadcast(event)



                
            except Exception as e:
                self.logger.error(f"Błąd w pętli zdarzeń: {e}")
                await asyncio.sleep(1) 

   


broker = EventBroker()  