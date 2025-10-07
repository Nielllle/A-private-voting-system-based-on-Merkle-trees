import React, { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { motion } from 'framer-motion';
import { 
  Clock, 
  Users, 
  Shield, 
  CheckCircle, 
  XCircle,
  Eye,
  EyeOff,
  AlertCircle
} from 'lucide-react';
import toast from 'react-hot-toast';

// Компоненты
import LoadingSpinner from '../components/common/LoadingSpinner';
import VotingCard from '../components/voting/VotingCard';
import VoteModal from '../components/voting/VoteModal';
import RevealModal from '../components/voting/RevealModal';
import SessionStatus from '../components/voting/SessionStatus';

// Хуки
import { useAuth } from '../hooks/useAuth';

// Сервисы
import { votingService } from '../services/votingService';
import { cryptoService } from '../services/cryptoService';

// Типы
import { VotingSession, Vote } from '../types/voting';

const VotingPage: React.FC = () => {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  
  // Состояние
  const [selectedSession, setSelectedSession] = useState<VotingSession | null>(null);
  const [showVoteModal, setShowVoteModal] = useState(false);
  const [showRevealModal, setShowRevealModal] = useState(false);
  const [userVote, setUserVote] = useState<Vote | null>(null);

  // Загрузка сессий голосования
  const { data: sessions, isLoading, error } = useQuery(
    'voting-sessions',
    votingService.getVotingSessions,
    {
      refetchInterval: 30000, // Обновление каждые 30 секунд
    }
  );

  // Мутация для подачи голоса
  const castVoteMutation = useMutation(
    votingService.castVote,
    {
      onSuccess: () => {
        toast.success('Голос успешно подан!');
        queryClient.invalidateQueries('voting-sessions');
        setShowVoteModal(false);
      },
      onError: (error: any) => {
        toast.error(error.response?.data?.detail || 'Ошибка подачи голоса');
      },
    }
  );

  // Мутация для раскрытия голоса
  const revealVoteMutation = useMutation(
    votingService.revealVote,
    {
      onSuccess: () => {
        toast.success('Голос успешно раскрыт!');
        queryClient.invalidateQueries('voting-sessions');
        setShowRevealModal(false);
      },
      onError: (error: any) => {
        toast.error(error.response?.data?.detail || 'Ошибка раскрытия голоса');
      },
    }
  );

  // Получение голоса пользователя для выбранной сессии
  useEffect(() => {
    if (selectedSession && user) {
      const vote = sessions?.find(s => s.id === selectedSession.id)?.userVote;
      setUserVote(vote || null);
    }
  }, [selectedSession, user, sessions]);

  // Обработчики
  const handleVote = async (choice: 'yes' | 'no') => {
    if (!selectedSession || !user) return;

    try {
      // Создание обязательства
      const { commitment, nonce } = cryptoService.createCommitment(choice);
      
      // Получение Merkle-доказательства
      const merkleProof = await votingService.getMerkleProof(
        selectedSession.id,
        user.id
      );

      // Подача голоса
      await castVoteMutation.mutateAsync({
        sessionId: selectedSession.id,
        commitment,
        merkleProof,
      });

      // Сохранение nonce в localStorage для последующего раскрытия
      localStorage.setItem(`vote_nonce_${selectedSession.id}`, nonce);
      localStorage.setItem(`vote_choice_${selectedSession.id}`, choice);

    } catch (error) {
      console.error('Ошибка подачи голоса:', error);
    }
  };

  const handleReveal = async () => {
    if (!selectedSession || !user) return;

    const nonce = localStorage.getItem(`vote_nonce_${selectedSession.id}`);
    const choice = localStorage.getItem(`vote_choice_${selectedSession.id}`);

    if (!nonce || !choice) {
      toast.error('Данные для раскрытия голоса не найдены');
      return;
    }

    try {
      await revealVoteMutation.mutateAsync({
        sessionId: selectedSession.id,
        choice: choice as 'yes' | 'no',
        nonce,
      });

      // Очистка localStorage
      localStorage.removeItem(`vote_nonce_${selectedSession.id}`);
      localStorage.removeItem(`vote_choice_${selectedSession.id}`);

    } catch (error) {
      console.error('Ошибка раскрытия голоса:', error);
    }
  };

  const getSessionStatus = (session: VotingSession) => {
    const now = new Date();
    const startTime = new Date(session.startTime);
    const endTime = new Date(session.endTime);
    const revealTime = new Date(session.revealTime);

    if (now < startTime) return 'scheduled';
    if (now >= startTime && now <= endTime) return 'voting';
    if (now > endTime && now < revealTime) return 'waiting';
    if (now >= revealTime && !session.finalized) return 'revealing';
    return 'finished';
  };

  const canVote = (session: VotingSession) => {
    if (!user) return false;
    const status = getSessionStatus(session);
    return status === 'voting' && !session.userVote;
  };

  const canReveal = (session: VotingSession) => {
    if (!user || !session.userVote) return false;
    const status = getSessionStatus(session);
    return status === 'revealing' && !session.userVote.revealed;
  };

  if (isLoading) {
    return <LoadingSpinner />;
  }

  if (error) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="bg-red-50 border border-red-200 rounded-lg p-6 text-center">
          <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-red-800 mb-2">
            Ошибка загрузки
          </h2>
          <p className="text-red-600">
            Не удалось загрузить сессии голосования
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Заголовок */}
      <div className="text-center mb-8">
        <motion.h1
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-4xl font-bold text-gray-900 mb-4"
        >
          Приватное голосование
        </motion.h1>
        <motion.p
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="text-lg text-gray-600 max-w-2xl mx-auto"
        >
          Участвуйте в безопасном и анонимном голосовании с использованием 
          криптографических технологий
        </motion.p>
      </div>

      {/* Статистика */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="bg-white rounded-lg shadow-sm p-6 border border-gray-200"
        >
          <div className="flex items-center">
            <Clock className="w-8 h-8 text-blue-500 mr-3" />
            <div>
              <p className="text-sm font-medium text-gray-600">Активные</p>
              <p className="text-2xl font-bold text-gray-900">
                {sessions?.filter(s => getSessionStatus(s) === 'voting').length || 0}
              </p>
            </div>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="bg-white rounded-lg shadow-sm p-6 border border-gray-200"
        >
          <div className="flex items-center">
            <Users className="w-8 h-8 text-green-500 mr-3" />
            <div>
              <p className="text-sm font-medium text-gray-600">Всего сессий</p>
              <p className="text-2xl font-bold text-gray-900">
                {sessions?.length || 0}
              </p>
            </div>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="bg-white rounded-lg shadow-sm p-6 border border-gray-200"
        >
          <div className="flex items-center">
            <Shield className="w-8 h-8 text-purple-500 mr-3" />
            <div>
              <p className="text-sm font-medium text-gray-600">Завершенные</p>
              <p className="text-2xl font-bold text-gray-900">
                {sessions?.filter(s => s.finalized).length || 0}
              </p>
            </div>
          </div>
        </motion.div>
      </div>

      {/* Список сессий */}
      <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
        {sessions?.map((session, index) => (
          <motion.div
            key={session.id}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 * index }}
          >
            <VotingCard
              session={session}
              status={getSessionStatus(session)}
              userVote={session.userVote}
              onVote={() => {
                setSelectedSession(session);
                setShowVoteModal(true);
              }}
              onReveal={() => {
                setSelectedSession(session);
                setShowRevealModal(true);
              }}
              canVote={canVote(session)}
              canReveal={canReveal(session)}
            />
          </motion.div>
        ))}
      </div>

      {/* Модальные окна */}
      {selectedSession && (
        <>
          <VoteModal
            isOpen={showVoteModal}
            onClose={() => setShowVoteModal(false)}
            session={selectedSession}
            onVote={handleVote}
            isLoading={castVoteMutation.isLoading}
          />

          <RevealModal
            isOpen={showRevealModal}
            onClose={() => setShowRevealModal(false)}
            session={selectedSession}
            onReveal={handleReveal}
            isLoading={revealVoteMutation.isLoading}
          />
        </>
      )}
    </div>
  );
};

export default VotingPage;
