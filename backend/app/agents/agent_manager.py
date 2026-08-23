from datetime import datetime

from app.agents.agent_roles import AgentRole



class AgentManager:


    def __init__(self):

        self.agents = {

            AgentRole.CEO:
            {
                "name":"CEO Agent",
                "status":"active"
            },


            AgentRole.PRODUCT:
            {
                "name":"Product Agent",
                "status":"active"
            },


            AgentRole.MARKETING:
            {
                "name":"Marketing Agent",
                "status":"active"
            },


            AgentRole.SALES:
            {
                "name":"Sales Agent",
                "status":"active"
            },


            AgentRole.ANALYTICS:
            {
                "name":"Analytics Agent",
                "status":"active"
            },


            AgentRole.SECURITY:
            {
                "name":"Security Agent",
                "status":"active"
            }
,


            AgentRole.COMPLIANCE:
            {
                "name":"Anti-Ban Master",
                "status":"active"
            },


            AgentRole.MERCADO_LIVRE_COMPLIANCE:
            {
                "name":"Anti-Ban Mercado Livre",
                "status":"active"
            },


            AgentRole.SHOPEE_COMPLIANCE:
            {
                "name":"Anti-Ban Shopee",
                "status":"active"
            },


            AgentRole.AMAZON_BRASIL_COMPLIANCE:
            {
                "name":"Anti-Ban Amazon Brasil",
                "status":"active"
            },


            AgentRole.TIKTOK_SHOP_COMPLIANCE:
            {
                "name":"Anti-Ban TikTok Shop",
                "status":"active"
            }

,

            AgentRole.UGC_VIDEO_ORCHESTRATOR:
            {
                "name":"Orquestrador de Vídeos UGC",
                "status":"active"
            },

            AgentRole.UGC_VIDEO_AUTOMATION:
            {
                "name":"VideoSell AI Automation",
                "status":"active"
            }

,
            AgentRole.DROPSHIP_AUTOPILOT:
            {
                "name":"Dropship Autopilot Brain",
                "status":"active"
            }

        }


        self.logs = []



    def get_agents(self):

        return self.agents



    def register_action(
        self,
        agent,
        action
    ):


        event = {

            "agent":agent,

            "action":action,

            "created_at":
            datetime.utcnow().isoformat()

        }


        self.logs.append(
            event
        )


        return event



    def history(self):

        return self.logs