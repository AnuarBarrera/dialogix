class AgentNotificationAdapter:
    def notify_agent(self, agent_id: str, message: str):
        print(f"[Adapter] Notificando a agente {agent_id}: {message}")

class ExternalRoutingSystemAdapter:
    def send_to_external_router(self, data: dict) -> dict:
        print(f"[Adapter] Enviando datos a sistema de enrutamiento externo: {data}")
        return {"external_routing_decision": "simulated_decision"}
