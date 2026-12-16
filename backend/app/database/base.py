from app.database.database import Base

from app.models.user import User
from app.models.mood import MoodEntry
from app.models.journal import JournalEntry
from app.models.emotion import EmotionEntry
from app.models.habit import Habit, HabitLog
from app.models.sleep import SleepEntry
from app.models.activity import ActivityEntry
from app.models.goal import Goal, GoalProgressEntry
from app.models.digital_twin import DigitalTwin, DigitalTwinSnapshot
from app.models.insight import Insight
from app.models.recommendation import Recommendation
from app.models.notification import Notification
from app.models.companion import CompanionConversation, CompanionMessage
from app.models.password_reset import PasswordResetToken
from app.models.intelligence import CompanionMemoryNote, RevokedSession, WellnessKnowledgeIndex

# Register source lifecycle hooks when the model registry is loaded.
from app.services import twin_invalidation
