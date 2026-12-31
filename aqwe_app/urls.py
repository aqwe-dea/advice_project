from rest_framework.routers import DefaultRouter
from rest_framework import routers, viewsets
from backend.urls import path
from backend.urls import include
from backend.settings import BASE_DIR
from django.conf import settings
from django.conf.urls.static import static
from .views import AdviceViewSet
from .views import UserHistoryViewSet
from .views import CreatePaymentIntentView
from .views import CreateDetailedAdviceView
from .views import ChatView
from .views import GenerateCourseView, BuildCourseBookView
from .views import LegalDocumentAnalysisView
from .views import FinancialAnalysisView
from .views import PhotoRestorationView
from .views import MedicalImageView
from .views import ThreeDToProjectView
from .views import HealthRecommendationView
from .views import BusinessPlanView
from .views import PresentationGenerationView
from .views import InvestmentAnalysisView
from .views import MarketingStrategyView
from .views import TravelPlannerView
from .views import CompetitorAnalysisView
from .views import CommunicationOptimizationView
from .views import AgentChatView
from .views import SmartAgentView
from .views import ImageGeneratorView
from .views import CodeGeneratorView
from .views import VideoGeneratorView
from .views import VoiceGeneratorView
from .views import LiveimageGeneratorView
from .views import InstrumentalGeneratorView
from .views import CharacterGeneratorView
from .views import ImageEditView
from .views import FluxGenView
from .views import MinimaxGenView
from .views import WanGenView
from .views import ViduGenView
from .views import SeedanceGenView
from .views import MuseGenView
from .views import GeminittsGenView
from .views import OmnihumanGenView
from .views import VolcengineGenView
from .views import GoogleNanoView
from .views import LongcatAvatarView
from .views import HappyWanView
from .views import KlingImagesView
from .views import KlingPageView
from .views import LtxVideoView
from .views import KieUpscalerView
from .views import Seed3DView
from .views import PixVerseView
from .views import GptSvgView
from .views import GptGifView
from .views import CreateSessionView
from .views import CreateCheckoutSessionView
from .views import SessionStatusView
from .views import HandleStripeWebhookView
from .views import AgentGptView
from .views import AgentClaView
from .views import AgentGemView
from .views import TeacherAgentView
from .views import IntegratorAgentView
from .views import ToolManagerView
from .views import DirectorAgentView
from .views import ComposerAgentView
from .views import InsiderAgentView
from .views import MarketerAgentView
from .views import InvestorAgentView
from .views import FreelancerAgentView
from .views import JournalistAgentView
from .views import ContentMakerView
from .views import AuditorCheckerView
from .views import PartnerRepresentativeView
from .views import LeadManagerView
from .views import ManagerBriefcaseAssetsView
from .views import SellerDealerView
from .views import AuthorAgentView
from .views import StatsView
from .views import DashboardView
from .views import sitemap_view, robots_view
from .views import SmartView
from django.views.static import serve
from pathlib import Path

router = DefaultRouter()
router.register(r'advice', AdviceViewSet)
router.register(r'user-history', UserHistoryViewSet)

app_name = 'aqwe_app'

urlpatterns = [
    path('', include(router.urls)),
    path('advice/<int:pk>/', AdviceViewSet.as_view({'get': 'retrieve'}), name='advice-detail'),
    path('create-detailed-advice/', CreateDetailedAdviceView.as_view(), name='create-detailed-advice'),
    path('chat/', ChatView.as_view(), name='chat'),
    path('generate-course/', GenerateCourseView.as_view(), name='generate-course'),
    path('generate-course/build_course_book/', BuildCourseBookView.as_view(), name='build-course-book'),
    path('legal-document-analysis/', LegalDocumentAnalysisView.as_view(), name='legal-document-analysis'),
    path('financial-analysis/', FinancialAnalysisView.as_view(), name='finacial-analysis'),
    path('photo-restoration/', PhotoRestorationView.as_view(), name='photo-restoration'),
    path('medical-image-analysis/', MedicalImageView.as_view(), name='medical-image-analysis'),
    path('3d-to-project/', ThreeDToProjectView.as_view(), name='3d-to-project'),
    path('health-recommendation/', HealthRecommendationView.as_view(), name='health-recommendation'),
    path('business-plan/', BusinessPlanView.as_view(), name='business-plan'),
    path('generate-presentation/', PresentationGenerationView.as_view(), name='generate-presentation'),
    path('investment-analysis/', InvestmentAnalysisView.as_view(), name='investment-analysis'),
    path('marketing-strategy/', MarketingStrategyView.as_view(), name='marketing-strategy'),
    path('travel-planner/', TravelPlannerView.as_view(), name='travel-planner'),
    path('competitor-analysis/', CompetitorAnalysisView.as_view(), name='competitor-analysis'),
    path('communication-optimization/', CommunicationOptimizationView.as_view(), name='communication-optimization'),
    path('agent-chat/', AgentChatView.as_view(), name='agent-chat'),
    path('generate-image/', ImageGeneratorView.as_view(), name='generate-image'),
    path('generate-code/', CodeGeneratorView.as_view(), name='generate-code'),
    path('generate-video/', VideoGeneratorView.as_view(), name='generate-video'),
    path('generate-voice/', VoiceGeneratorView.as_view(), name='generate-voice'),
    path('generate-liveimage/', LiveimageGeneratorView.as_view(), name='generate-liveimage'),
    path('generate-character/', CharacterGeneratorView.as_view(), name='generate-character'),
    path('generate-instrumental/', InstrumentalGeneratorView.as_view(), name='generate-instrumental'),
    path('image-edit/', ImageEditView.as_view(), name='image-edit'),
    path('flux-gen/', FluxGenView.as_view(), name='flux-gen'),
    path('minimax-gen/', MinimaxGenView.as_view(), name='minimax-gen'),
    path('wan-gen/', WanGenView.as_view(), name='wan-gen'),
    path('vidu-gen/', ViduGenView.as_view(), name='vidu-gen'),
    path('seedance-gen/', SeedanceGenView.as_view(), name='seedance-gen'),
    path('muse-gen/', MuseGenView.as_view(), name='muse-gen'),
    path('geminitts-gen/', GeminittsGenView.as_view(), name='geminitts-gen'),
    path('omnihuman-gen/', OmnihumanGenView.as_view(), name='omnihuman-gen'),
    path('volcengine-gen/', VolcengineGenView.as_view(), name='volcengine-gen'),
    path('google-nano/', GoogleNanoView.as_view(), name='google-nano'),
    path('longcat-avatar/', LongcatAvatarView.as_view(), name='longcat-avatar'),
    path('happy-wan/', HappyWanView.as_view(), name='happy-wan'),
    path('kling-images/', KlingImagesView.as_view(), name='kling-images'),
    path('kling-page/', KlingPageView.as_view(), name='kling-page'),
    path('ltx-video/', LtxVideoView.as_view(), name='ltx-video'),
    path('kie-upscaler/', KieUpscalerView.as_view(), name='kie-upscaler'),
    path('seed-3d/', Seed3DView.as_view(), name='seed-3d'),
    path('pix-verse/', PixVerseView.as_view(), name='pix-verse'),
    path('gpt-svg/', GptSvgView.as_view(), name='gpt-svg'),
    path('gpt-gif/', GptGifView.as_view(), name='gpt-gif'),
    path('smart-agent/', SmartAgentView.as_view(), name='smart-agent'),
    path('agent-gpt/', AgentGptView.as_view(), name='agent-gpt'),
    path('agent-cla/', AgentClaView.as_view(), name='agent-cla'),
    path('agent-gem/', AgentGemView.as_view(), name='agent-gem'),
    path('agent-teacher/', TeacherAgentView.as_view(), name='agent-teacher'),
    path('agent-integrator/', IntegratorAgentView.as_view(), name='agent-integrator'),
    path('agent-toolmanager/', ToolManagerView.as_view(), name='agent-toolmanager'),
    path('agent-director/', DirectorAgentView.as_view(), name='agent-director'),
    path('agent-composer/', ComposerAgentView.as_view(), name='agent-composer'),
    path('agent-insider/', InsiderAgentView.as_view(), name='agent-insider'),
    path('agent-marketer/', MarketerAgentView.as_view(), name='agent-marketer'),
    path('agent-investor/', InvestorAgentView.as_view(), name='agent-investor'),
    path('agent-freelancer/', FreelancerAgentView.as_view(), name='agent-freelancer'),
    path('journalist/', JournalistAgentView.as_view(), name='journalist_agent'),
    path('content-maker/', ContentMakerView.as_view(), name='content-maker'),
    path('auditor-checker/', AuditorCheckerView.as_view(), name='auditor-checker'),
    path('partner-representative/', PartnerRepresentativeView.as_view(), name='partner-representative'),
    path('lead-manager/', LeadManagerView.as_view(), name='lead-manager'),
    path('manager-briefcase-assets/', ManagerBriefcaseAssetsView.as_view(), name='manager-briefcase-assets'),
    path('seller-dealer/', SellerDealerView.as_view(), name='seller-dealer'),
    path('author-agent/', AuthorAgentView.as_view(), name='author-agent'),
    path('statistic/', StatsView.as_view(), name='statistic'),
    path('funnel/', DashboardView.as_view(), name='funnel'),
    path('sitemap.xml', sitemap_view),
    path('robots.txt', robots_view),
    path('routing/', SmartView.as_view(), name='router-agents'),
    path('create-payment-intent/', CreatePaymentIntentView.as_view(), name='create-payment-intent'),
    path('create-session/', CreateSessionView.as_view(), name='create-session'),
    path('create-checkout-session/', CreateCheckoutSessionView.as_view(), name='create-checkout-session'),
    path('session-status/', SessionStatusView.as_view(), name='session-status'),
    path('stripe-webhook/', HandleStripeWebhookView.as_view(), name='stripe-webhook'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)