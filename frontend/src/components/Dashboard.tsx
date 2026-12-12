import React, { useState } from 'react';
import { colors } from "../theme"; // Убедись, что путь к теме верный

// --- Типы данных для дашборда ---
interface Task {
  id: string;
  title: string;
  client: string;
  creditCost: number;
  status: 'new' | 'in_progress' | 'await_payment' | 'completed';
}

function Dashboard() {
  // --- Моковые данные (позже заменим на реальные запросы к API / MD-реестру) ---
  const [tasks, setTasks] = useState<Task[]>([
    { id: 'T001', title: 'Дизайн комнаты (Изометрия)', client: 'Евгения', creditCost: 150, status: 'in_progress' },
    { id: 'T002', title: 'Аудит профиля Kwork', client: 'Анна Д.', creditCost: 50, status: 'new' },
    { id: 'T003', title: 'Видео-приветствие (Omnihuman)', client: 'Внутренний', creditCost: 400, status: 'await_payment' },
    { id: 'T004', title: 'Логотип + Векторный набор', client: 'Студия "Свет"', creditCost: 200, status: 'completed' },
  ]);

  const creditsCurrent = 4600;
  const creditsTarget = 10000;
  const creditPercentage = (creditsCurrent / creditsTarget) * 100;

  // --- Фильтрация задач по колонкам ---
  const columns = {
    new: tasks.filter(t => t.status === 'new'),
    in_progress: tasks.filter(t => t.status === 'in_progress'),
    await_payment: tasks.filter(t => t.status === 'await_payment'),
    completed: tasks.filter(t => t.status === 'completed'),
  };

  // --- Компонент карточки задачи ---
  const TaskCard = ({ task }: { task: Task }) => (
    <div style={{
      backgroundColor: 'rgba(255, 255, 255, 0.08)',
      borderRadius: '8px',
      padding: '12px',
      marginBottom: '10px',
      borderLeft: `3px solid ${colors.primary}`,
      boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
      cursor: 'grab',
      transition: 'transform 0.2s'
    }}
    onMouseEnter={(e) => (e.currentTarget.style.transform = 'translateY(-2px)')}
    onMouseLeave={(e) => (e.currentTarget.style.transform = 'translateY(0)')}
    >
      <div style={{ fontSize: '0.9rem', fontWeight: '600', color: colors.textPrimary, marginBottom: '6px' }}>
        {task.title}
      </div>
      <div style={{ fontSize: '0.8rem', color: colors.textSecondary, display: 'flex', justifyContent: 'space-between' }}>
        <span>👤 {task.client}</span>
        <span style={{ color: colors.gold }}>⚡ {task.creditCost} кр.</span>
      </div>
    </div>
  );

  // --- Компонент колонки Kanban ---
  const KanbanColumn = ({ title, icon, tasksList, color }: { title: string, icon: string, tasksList: Task[], color: string }) => (
    <div style={{
      backgroundColor: 'rgba(255, 255, 255, 0.03)',
      borderRadius: '12px',
      padding: '16px',
      minWidth: '260px',
      flex: 1,
      border: `1px solid rgba(255, 255, 255, 0.05)`
    }}>
      <div style={{ 
        fontSize: '1rem', 
        fontWeight: '700', 
        color: color, 
        marginBottom: '16px', 
        display: 'flex', 
        alignItems: 'center', 
        gap: '8px',
        paddingBottom: '8px',
        borderBottom: `1px solid rgba(255,255,255,0.1)`
      }}>
        {icon} {title} <span style={{ fontSize: '0.8rem', opacity: 0.7 }}>({tasksList.length})</span>
      </div>
      {tasksList.length === 0 ? (
        <div style={{ textAlign: 'center', color: colors.textSecondary, fontSize: '0.85rem', padding: '20px 0' }}>
          Нет задач
        </div>
      ) : (
        tasksList.map(task => <TaskCard key={task.id} task={task} />)
      )}
    </div>
  );

  return (
    <div style={{ 
      display: 'flex', 
      minHeight: '100vh', 
      backgroundColor: 'rgba(30, 30, 40, 0.95)', 
      color: colors.textPrimary,
      fontFamily: "'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
    }}>
      
      {/* 1. ЛЕВАЯ ПАНЕЛЬ НАВИГАЦИИ */}
      <aside style={{
        width: '260px',
        backgroundColor: 'rgba(20, 20, 30, 0.9)',
        borderRight: '1px solid rgba(255, 255, 255, 0.05)',
        padding: '24px 16px',
        display: 'flex',
        flexDirection: 'column',
        gap: '8px'
      }}>
        <h2 style={{ color: colors.primary, fontSize: '1.5rem', marginBottom: '32px', textAlign: 'center' }}>
          АКВИ <span style={{ fontSize: '0.9rem', color: colors.gold }}>Dashboard</span>
        </h2>
        
        {['🌊 Воронка заявок', '📝 Активные задачи (MD)', '⚡ Баланс кредитов KIE', '🎨 Портфолио агентов', '⚙️ Настройки'].map((item, idx) => (
          <div key={idx} style={{
            padding: '12px 16px',
            borderRadius: '8px',
            backgroundColor: idx === 0 ? 'rgba(122, 106, 200, 0.2)' : 'transparent',
            color: idx === 0 ? colors.primary : colors.textSecondary,
            cursor: 'pointer',
            transition: 'all 0.2s',
            fontWeight: idx === 0 ? '600' : '400'
          }}
          onMouseEnter={(e) => { if(idx !== 0) e.currentTarget.style.backgroundColor = 'rgba(255,255,255,0.05)' }}
          onMouseLeave={(e) => { if(idx !== 0) e.currentTarget.style.backgroundColor = 'transparent' }}
          >
            {item}
          </div>
        ))}
      </aside>

      {/* 2. ОСНОВНОЙ КОНТЕНТ */}
      <main style={{ flex: 1, padding: '32px', overflowY: 'auto' }}>
        
        {/* Верхние виджеты */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '20px', marginBottom: '32px' }}>
          
          {/* Виджет 1: Кредиты */}
          <div style={{ backgroundColor: 'rgba(255, 255, 255, 0.05)', padding: '20px', borderRadius: '12px', border: '1px solid rgba(212, 175, 55, 0.3)' }}>
            <div style={{ fontSize: '0.9rem', color: colors.textSecondary, marginBottom: '8px' }}>Доступно кредитов KIE</div>
            <div style={{ fontSize: '1.8rem', fontWeight: 'bold', color: colors.gold, marginBottom: '12px' }}>
              {creditsCurrent} / {creditsTarget}
            </div>
            {/* Прогресс-бар */}
            <div style={{ width: '100%', height: '8px', backgroundColor: 'rgba(255,255,255,0.1)', borderRadius: '4px', overflow: 'hidden' }}>
              <div style={{ 
                width: `${creditPercentage}%`, 
                height: '100%', 
                backgroundColor: colors.gold,
                transition: 'width 0.5s ease'
              }}></div>
            </div>
          </div>

          {/* Виджет 2: Активные генерации */}
          <div style={{ backgroundColor: 'rgba(255, 255, 255, 0.05)', padding: '20px', borderRadius: '12px', border: '1px solid rgba(0, 240, 255, 0.3)' }}>
            <div style={{ fontSize: '0.9rem', color: colors.textSecondary, marginBottom: '8px' }}>Активных генераций сейчас</div>
            <div style={{ fontSize: '1.8rem', fontWeight: 'bold', color: '#00F0FF' }}>
              2 <span style={{ fontSize: '1rem', fontWeight: 'normal', color: colors.textSecondary }}>процесса</span>
            </div>
            <div style={{ fontSize: '0.8rem', color: colors.textSecondary, marginTop: '8px' }}>Content-Maker, Omnihuman</div>
          </div>

          {/* Виджет 3: Новые заявки */}
          <div style={{ backgroundColor: 'rgba(255, 255, 255, 0.05)', padding: '20px', borderRadius: '12px', border: '1px solid rgba(244, 194, 215, 0.3)' }}>
            <div style={{ fontSize: '0.9rem', color: colors.textSecondary, marginBottom: '8px' }}>Новых заявок сегодня</div>
            <div style={{ fontSize: '1.8rem', fontWeight: 'bold', color: colors.pink }}>
              1 <span style={{ fontSize: '1rem', fontWeight: 'normal', color: colors.textSecondary }}>через Formspree</span>
            </div>
            <div style={{ fontSize: '0.8rem', color: colors.textSecondary, marginTop: '8px' }}>ID формы: mdezerrp</div>
          </div>
        </div>

        {/* 3. KANBAN-ДОСКА ВОРОНКИ */}
        <h3 style={{ color: colors.textPrimary, marginBottom: '20px', fontSize: '1.3rem' }}>🌊 Воронка выполнения задач</h3>
        <div style={{ display: 'flex', gap: '20px', overflowX: 'auto', paddingBottom: '20px' }}>
          <KanbanColumn title="Новая" icon="🆕" tasksList={columns.new} color="#F4C2D7" />
          <KanbanColumn title="В работе (Агенты)" icon="⚙️" tasksList={columns.in_progress} color="#00F0FF" />
          <KanbanColumn title="Ожидание оплаты" icon="💰" tasksList={columns.await_payment} color="#D4AF37" />
          <KanbanColumn title="Завершено" icon="🏁" tasksList={columns.completed} color="#4CAF50" />
        </div>

      </main>
    </div>
  );
}

export default Dashboard;