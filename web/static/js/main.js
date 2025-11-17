/**
 * INTEGRA-NUVEM - Main JavaScript
 * ================================
 * Funcionalidades principais da interface web
 */

// Inicialização quando o DOM estiver carregado
document.addEventListener('DOMContentLoaded', async () => {
    console.log('INTEGRA-NUVEM initialized');

    // Atualizar contador de sessões ativas
    await updateSessionsCount();

    // Atualizar contador a cada 30 segundos
    setInterval(updateSessionsCount, 30000);
});

/**
 * Atualizar contador de sessões ativas
 */
async function updateSessionsCount() {
    try {
        const data = await api.listSessions();
        const count = data.sessoes_ativas || 0;

        const element = document.getElementById('sessoes-ativas');
        if (element) {
            animateNumber(element, count);
        }
    } catch (error) {
        console.error('Erro ao atualizar sessões:', error);
    }
}

/**
 * Animar transição de números
 */
function animateNumber(element, targetNumber) {
    const currentNumber = parseInt(element.textContent) || 0;
    const duration = 500; // ms
    const steps = 20;
    const increment = (targetNumber - currentNumber) / steps;
    let current = currentNumber;
    let step = 0;

    const timer = setInterval(() => {
        step++;
        current += increment;

        if (step >= steps) {
            element.textContent = targetNumber;
            clearInterval(timer);
        } else {
            element.textContent = Math.round(current);
        }
    }, duration / steps);
}

/**
 * Mostrar notificação toast
 */
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;

    document.body.appendChild(toast);

    // Animar entrada
    setTimeout(() => toast.classList.add('show'), 100);

    // Remover após 3 segundos
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

/**
 * Formatar data para exibição
 */
function formatDate(dateString) {
    const date = new Date(dateString);
    return new Intl.DateTimeFormat('pt-BR', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
    }).format(date);
}

/**
 * Copiar texto para clipboard
 */
async function copyToClipboard(text) {
    try {
        await navigator.clipboard.writeText(text);
        showToast('Copiado para área de transferência!', 'success');
    } catch (error) {
        showToast('Erro ao copiar', 'error');
    }
}

/**
 * Validar email
 */
function isValidEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

/**
 * Debounce function
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * Loading spinner
 */
function showLoading(element) {
    element.innerHTML = `
        <div class="loading-spinner">
            <div class="spinner"></div>
            <span>Carregando...</span>
        </div>
    `;
}

function hideLoading(element, originalContent) {
    element.innerHTML = originalContent;
}

// Exportar funções globalmente
if (typeof window !== 'undefined') {
    window.updateSessionsCount = updateSessionsCount;
    window.showToast = showToast;
    window.formatDate = formatDate;
    window.copyToClipboard = copyToClipboard;
    window.isValidEmail = isValidEmail;
    window.debounce = debounce;
    window.showLoading = showLoading;
    window.hideLoading = hideLoading;
}
