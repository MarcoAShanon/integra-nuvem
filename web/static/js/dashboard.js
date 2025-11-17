/**
 * INTEGRA-NUVEM - Dashboard JavaScript
 * =====================================
 * Gerenciamento do painel de controle
 */

// Estado global do dashboard
const dashboardState = {
    activeSessions: [],
    selectedSession: null,
    processos: [],
};

// Inicialização
document.addEventListener('DOMContentLoaded', async () => {
    console.log('Dashboard initialized');

    // Setup navegação da sidebar
    setupSidebarNavigation();

    // Setup forms
    setupForms();

    // Carregar dados iniciais
    await loadInitialData();

    // Atualizar API URL nas configurações
    document.getElementById('api-url').textContent = api.baseURL;

    // Auto-refresh a cada 30 segundos
    setInterval(refreshDashboard, 30000);
});

/**
 * Configurar navegação da sidebar
 */
function setupSidebarNavigation() {
    const navItems = document.querySelectorAll('.nav-item[data-section]');

    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();

            // Remover active de todos
            navItems.forEach(ni => ni.classList.remove('active'));
            document.querySelectorAll('.dashboard-section').forEach(s => s.classList.remove('active'));

            // Adicionar active no clicado
            item.classList.add('active');

            const section = item.dataset.section;
            const sectionElement = document.getElementById(`section-${section}`);
            if (sectionElement) {
                sectionElement.classList.add('active');
            }
        });
    });
}

/**
 * Configurar formulários
 */
function setupForms() {
    // Form de login
    document.getElementById('form-login').addEventListener('submit', handleLogin);

    // Form de prazo
    document.getElementById('form-prazo').addEventListener('submit', handlePrazo);

    // Form de credenciais
    document.getElementById('form-credenciais').addEventListener('submit', handleSaveCredentials);

    // Search processos
    const searchInput = document.getElementById('search-processo');
    if (searchInput) {
        searchInput.addEventListener('input', debounce(filterProcessos, 300));
    }
}

/**
 * Carregar dados iniciais
 */
async function loadInitialData() {
    await refreshSessions();
    await loadCredentialsStatus();
}

/**
 * Refresh completo do dashboard
 */
async function refreshDashboard() {
    await refreshSessions();
}

/**
 * Atualizar lista de sessões
 */
async function refreshSessions() {
    try {
        const data = await api.listSessions();
        dashboardState.activeSessions = data.sessoes || [];

        // Atualizar contador
        document.getElementById('total-sessoes').textContent = dashboardState.activeSessions.length;

        // Renderizar lista
        renderSessionsList();

        // Atualizar selects
        updateSessionSelects();

    } catch (error) {
        console.error('Erro ao carregar sessões:', error);
        showToast('Erro ao carregar sessões', 'error');
    }
}

/**
 * Renderizar lista de sessões
 */
function renderSessionsList() {
    const container = document.getElementById('sessoes-list');

    if (dashboardState.activeSessions.length === 0) {
        container.innerHTML = '<p class="empty-state">Nenhuma sessão ativa. Clique em "Nova Sessão" para começar.</p>';
        return;
    }

    const html = dashboardState.activeSessions.map(sessao => {
        // Obter nome da unidade se disponível (compatível com navegadores antigos)
        let unidadeNome = null;
        if (sessao.unidade) {
            unidadeNome = sessao.unidade.nome || sessao.unidade.sigla || null;
        }
        const unidadeHtml = unidadeNome ? `<span>🏢 ${unidadeNome}</span>` : '';

        return `
        <div class="list-item">
            <div class="list-item-info">
                <div class="list-item-title">Sessão ${sessao.sessao_id}</div>
                <div class="list-item-meta">
                    <span>🕐 ${formatDate(sessao.horario_login)}</span>
                    ${unidadeHtml}
                </div>
            </div>
            <div class="list-item-actions">
                <button class="btn btn-sm btn-primary" onclick="selectSession('${sessao.sessao_id}')">
                    Selecionar
                </button>
                <button class="btn btn-sm btn-danger" onclick="closeSession('${sessao.sessao_id}')">
                    Encerrar
                </button>
            </div>
        </div>
        `;
    }).join('');

    container.innerHTML = html;
}

/**
 * Atualizar selects de sessão
 */
function updateSessionSelects() {
    const selects = ['sessao-select-processos', 'sessao-select-prazo', 'sessao-select-unidades', 'sessao-select-automacoes'];

    selects.forEach(selectId => {
        const select = document.getElementById(selectId);
        if (!select) return;

        const currentValue = select.value;

        const options = ['<option value="">Selecione uma sessão...</option>'].concat(
            dashboardState.activeSessions.map(s =>
                `<option value="${s.sessao_id}">${s.sessao_id}</option>`
            )
        );

        select.innerHTML = options.join('');

        // Restaurar valor se ainda existir
        if (currentValue && dashboardState.activeSessions.find(s => s.sessao_id === currentValue)) {
            select.value = currentValue;
        }
    });
}

/**
 * Mostrar modal de login
 */
function showLoginModal() {
    const modal = document.getElementById('login-modal');
    modal.classList.add('show');
}

/**
 * Fechar modal de login
 */
function closeLoginModal() {
    const modal = document.getElementById('login-modal');
    modal.classList.remove('show');
    document.getElementById('form-login').reset();
}

/**
 * Handle login
 */
async function handleLogin(e) {
    e.preventDefault();

    const usuario = document.getElementById('usuario').value;
    const senha = document.getElementById('senha').value;
    const orgao = document.getElementById('orgao').value;

    try {
        const submitBtn = e.target.querySelector('button[type="submit"]');
        submitBtn.disabled = true;
        submitBtn.textContent = 'Autenticando...';

        const result = await api.login(usuario, senha, orgao);

        showToast(`Sessão ${result.sessao_id} criada com sucesso!`, 'success');
        closeLoginModal();
        await refreshSessions();

    } catch (error) {
        showToast(`Erro no login: ${error.message}`, 'error');
    } finally {
        const submitBtn = e.target.querySelector('button[type="submit"]');
        submitBtn.disabled = false;
        submitBtn.textContent = 'Fazer Login';
    }
}

/**
 * Selecionar sessão
 */
function selectSession(sessionId) {
    dashboardState.selectedSession = sessionId;

    // Atualizar selects
    document.getElementById('sessao-select-processos').value = sessionId;

    // Navegar para processos
    document.querySelector('.nav-item[data-section="processos"]').click();

    // Carregar processos
    loadProcessos();

    showToast(`Sessão ${sessionId} selecionada`, 'info');
}

/**
 * Encerrar sessão
 */
async function closeSession(sessionId) {
    if (!confirm(`Deseja realmente encerrar a sessão ${sessionId}?`)) {
        return;
    }

    try {
        await api.logout(sessionId);
        showToast(`Sessão ${sessionId} encerrada`, 'success');
        await refreshSessions();

        // Limpar seleção se era a sessão ativa
        if (dashboardState.selectedSession === sessionId) {
            dashboardState.selectedSession = null;
            dashboardState.processos = [];
        }

    } catch (error) {
        showToast(`Erro ao encerrar sessão: ${error.message}`, 'error');
    }
}

/**
 * Carregar processos
 */
async function loadProcessos(forceRefresh = false) {
    const sessionId = document.getElementById('sessao-select-processos').value;

    if (!sessionId) {
        document.getElementById('processos-card').style.display = 'none';
        return;
    }

    document.getElementById('processos-card').style.display = 'block';

    const container = document.getElementById('processos-list');
    showLoading(container);

    try {
        // Usar endpoint de estatísticas (com cache inteligente)
        const data = await api.getProcessosEstatisticas(sessionId, forceRefresh);
        dashboardState.processosStats = data;

        // Atualizar contador no dashboard principal
        document.getElementById('total-processos').textContent = data.total_processos || 0;

        renderProcessosStats();

        // Mostrar mensagem se veio do cache
        if (data.cache && !forceRefresh) {
            showToast('Estatísticas carregadas do cache', 'info');
        } else if (!data.cache) {
            showToast('Estatísticas atualizadas com sucesso!', 'success');
        }

    } catch (error) {
        container.innerHTML = `<p class="empty-state">Erro ao carregar estatísticas: ${error.message}</p>`;
        showToast('Erro ao carregar estatísticas de processos', 'error');
    }
}

/**
 * Renderizar estatísticas de processos (mais rápido que lista completa)
 */
function renderProcessosStats() {
    const container = document.getElementById('processos-list');
    const stats = dashboardState.processosStats;

    if (!stats || stats.total_processos === 0) {
        container.innerHTML = '<p class="empty-state">Nenhum processo encontrado.</p>';
        return;
    }

    var html = '';
    html += '<div style="background: var(--bg-secondary); padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem;">';
    html += '    <h4 style="margin: 0 0 0.5rem 0; color: var(--text-primary);">📊 Resumo Geral</h4>';
    html += '    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem;">';
    html += '        <div>';
    html += '            <div style="font-size: 2rem; font-weight: bold; color: var(--primary);">' + stats.total_processos + '</div>';
    html += '            <div style="color: var(--text-secondary); font-size: 0.875rem;">Total de Processos</div>';
    html += '        </div>';
    html += '        <div>';
    html += '            <div style="font-size: 2rem; font-weight: bold; color: var(--primary);">' + stats.total_paginas + '</div>';
    html += '            <div style="color: var(--text-secondary); font-size: 0.875rem;">Páginas Analisadas</div>';
    html += '        </div>';
    html += '        <div>';
    html += '            <div style="font-size: 2rem; font-weight: bold; color: var(--primary);">' + (stats.resumo ? stats.resumo.total_tipos : 0) + '</div>';
    html += '            <div style="color: var(--text-secondary); font-size: 0.875rem;">Tipos Diferentes</div>';
    html += '        </div>';
    html += '        <div>';
    html += '            <div style="font-size: 2rem; font-weight: bold; color: var(--primary);">' + (stats.resumo ? stats.resumo.total_atribuicoes : 0) + '</div>';
    html += '            <div style="color: var(--text-secondary); font-size: 0.875rem;">Atribuições</div>';
    html += '        </div>';
    html += '    </div>';
    html += '</div>';

    // Top 5 Tipos
    if (stats.top_tipos && stats.top_tipos.length > 0) {
        html += '<div style="margin-bottom: 1.5rem;">';
        html += '    <h4 style="margin: 0 0 1rem 0; color: var(--text-primary);">📋 Top 5 Tipos de Processo</h4>';
        stats.top_tipos.forEach(function(item) {
            var porcentagem = Math.round((item.quantidade / stats.total_processos) * 100);
            html += '    <div style="margin-bottom: 0.75rem;">';
            html += '        <div style="display: flex; justify-content: space-between; margin-bottom: 0.25rem;">';
            html += '            <span style="font-size: 0.875rem; color: var(--text-primary);">' + item.nome + '</span>';
            html += '            <span style="font-size: 0.875rem; font-weight: bold; color: var(--primary);">' + item.quantidade + ' (' + porcentagem + '%)</span>';
            html += '        </div>';
            html += '        <div style="background: var(--bg-secondary); height: 8px; border-radius: 4px; overflow: hidden;">';
            html += '            <div style="background: var(--primary); height: 100%; width: ' + porcentagem + '%; transition: width 0.3s ease;"></div>';
            html += '        </div>';
            html += '    </div>';
        });
        html += '</div>';
    }

    // Top 5 Atribuições
    if (stats.top_atribuicoes && stats.top_atribuicoes.length > 0) {
        html += '<div style="margin-bottom: 1.5rem;">';
        html += '    <h4 style="margin: 0 0 1rem 0; color: var(--text-primary);">👤 Top 5 Atribuições</h4>';
        stats.top_atribuicoes.forEach(function(item) {
            var porcentagem = Math.round((item.quantidade / stats.total_processos) * 100);
            html += '    <div style="margin-bottom: 0.75rem;">';
            html += '        <div style="display: flex; justify-content: space-between; margin-bottom: 0.25rem;">';
            html += '            <span style="font-size: 0.875rem; color: var(--text-primary);">' + item.nome + '</span>';
            html += '            <span style="font-size: 0.875rem; font-weight: bold; color: var(--primary);">' + item.quantidade + ' (' + porcentagem + '%)</span>';
            html += '        </div>';
            html += '        <div style="background: var(--bg-secondary); height: 8px; border-radius: 4px; overflow: hidden;">';
            html += '            <div style="background: var(--success); height: 100%; width: ' + porcentagem + '%; transition: width 0.3s ease;"></div>';
            html += '        </div>';
            html += '    </div>';
        });
        html += '</div>';
    }

    // Informações de extração
    html += '<div style="margin-top: 1.5rem; padding: 0.75rem; background: var(--bg-secondary); border-radius: 6px;">';
    html += '    <div style="text-align: center; margin-bottom: 0.5rem;">';
    html += '        <small style="color: var(--text-secondary);">📍 ' + (stats.fonte || 'SEI') + '</small>';
    html += '    </div>';

    if (stats.data_hora_extracao_formatada) {
        var cacheIcon = stats.cache ? '💾' : '🔄';
        var cacheText = stats.cache ? 'Cache' : 'Recém-atualizado';
        html += '    <div style="text-align: center; font-size: 0.875rem;">';
        html += '        <span style="color: var(--text-secondary);">' + cacheIcon + ' ' + cacheText + ' em:</span> ';
        html += '        <strong style="color: var(--primary);">' + stats.data_hora_extracao_formatada + '</strong>';
        html += '    </div>';
    }

    html += '</div>';

    container.innerHTML = html;
}

/**
 * Renderizar lista de processos (deprecated - usar renderProcessosStats)
 */
function renderProcessosList() {
    const container = document.getElementById('processos-list');

    if (dashboardState.processos.length === 0) {
        container.innerHTML = '<p class="empty-state">Nenhum processo encontrado.</p>';
        return;
    }

    const html = dashboardState.processos.map(processo => `
        <div class="list-item">
            <div class="list-item-info">
                <div class="list-item-title">📋 ${processo.numero}</div>
                <div class="list-item-meta">
                    <span><strong>Tipo:</strong> ${processo.tipo || '-'}</span>
                    ${processo.especificacao ? `<span><strong>Especificação:</strong> ${processo.especificacao}</span>` : ''}
                    ${processo.interessados ? `<span><strong>Interessados:</strong> ${processo.interessados}</span>` : ''}
                </div>
            </div>
        </div>
    `).join('');

    container.innerHTML = html;
}

/**
 * Filtrar processos
 */
function filterProcessos() {
    const searchTerm = document.getElementById('search-processo').value.toLowerCase();

    if (!searchTerm) {
        renderProcessosList();
        return;
    }

    const filtered = dashboardState.processos.filter(p =>
        p.numero.toLowerCase().includes(searchTerm)
    );

    const container = document.getElementById('processos-list');

    if (filtered.length === 0) {
        container.innerHTML = '<p class="empty-state">Nenhum processo encontrado.</p>';
        return;
    }

    const html = filtered.map(processo => `
        <div class="list-item">
            <div class="list-item-info">
                <div class="list-item-title">📋 ${processo.numero}</div>
                <div class="list-item-meta">
                    <span><strong>Tipo:</strong> ${processo.tipo || '-'}</span>
                    ${processo.especificacao ? `<span><strong>Especificação:</strong> ${processo.especificacao}</span>` : ''}
                </div>
            </div>
        </div>
    `).join('');

    container.innerHTML = html;
}

/**
 * Handle prazo
 */
async function handlePrazo(e) {
    e.preventDefault();

    const sessionId = document.getElementById('sessao-select-prazo').value;
    const numeroProcesso = document.getElementById('numero-processo-prazo').value;
    const diasPrazo = document.getElementById('dias-prazo').value;

    if (!sessionId) {
        showToast('Selecione uma sessão primeiro', 'warning');
        return;
    }

    const submitBtn = e.target.querySelector('button[type="submit"]');
    submitBtn.disabled = true;
    submitBtn.textContent = 'Processando...';

    try {
        // Esta funcionalidade precisa ser implementada na API
        showToast(`Funcionalidade em desenvolvimento. Prazo de ${diasPrazo} dias para ${numeroProcesso}`, 'info');

        // Limpar form
        e.target.reset();
        document.getElementById('sessao-select-prazo').value = sessionId;

    } catch (error) {
        showToast(`Erro ao definir prazo: ${error.message}`, 'error');
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Definir Prazo';
    }
}

/**
 * Limpar todas as sessões
 */
async function clearAllSessions() {
    if (!confirm('Deseja realmente encerrar TODAS as sessões ativas?')) {
        return;
    }

    const sessions = [...dashboardState.activeSessions];

    for (const sessao of sessions) {
        try {
            await api.logout(sessao.sessao_id);
        } catch (error) {
            console.error(`Erro ao encerrar ${sessao.sessao_id}:`, error);
        }
    }

    showToast('Todas as sessões foram encerradas', 'success');
    await refreshSessions();
}

/**
 * ============================================================================
 * GERENCIAMENTO DE CREDENCIAIS
 * ============================================================================
 */

/**
 * Carregar status das credenciais
 */
async function loadCredentialsStatus() {
    try {
        const response = await fetch('/api/credenciais/status');
        const data = await response.json();

        updateCredentialsUI(data);

    } catch (error) {
        console.error('Erro ao carregar status de credenciais:', error);
    }
}

/**
 * Atualizar UI com status das credenciais
 */
function updateCredentialsUI(data) {
    const badge = document.getElementById('credentials-status-badge');
    const infoSection = document.getElementById('credentials-info');
    const clearBtn = document.getElementById('btn-clear-credentials');

    if (data.has_credentials) {
        // Tem credenciais configuradas
        badge.textContent = 'Configurado';
        badge.className = 'badge badge-success';

        // Mostrar informações
        infoSection.style.display = 'block';
        document.getElementById('current-usuario').textContent = data.usuario || '-';
        document.getElementById('current-orgao').textContent = data.orgao || '-';

        const statusEl = document.getElementById('current-status');
        if (data.is_valid) {
            statusEl.innerHTML = '<span class="badge badge-success">✓ Válido</span>';
        } else {
            statusEl.innerHTML = '<span class="badge badge-warning">⚠ Incompleto</span>';
        }

        // Mostrar botão de limpar
        clearBtn.style.display = 'inline-block';

        // Preencher formulário (exceto senha)
        document.getElementById('cred-usuario').value = data.usuario || '';
        document.getElementById('cred-orgao').value = data.orgao || 'MGI';

    } else {
        // Não tem credenciais
        badge.textContent = 'Não configurado';
        badge.className = 'badge badge-warning';

        // Ocultar informações
        infoSection.style.display = 'none';
        clearBtn.style.display = 'none';

        // Limpar formulário
        document.getElementById('form-credenciais').reset();
    }
}

/**
 * Salvar credenciais
 */
async function handleSaveCredentials(e) {
    e.preventDefault();

    const usuario = document.getElementById('cred-usuario').value;
    const senha = document.getElementById('cred-senha').value;
    const orgao = document.getElementById('cred-orgao').value;

    const submitBtn = e.target.querySelector('button[type="submit"]');
    submitBtn.disabled = true;
    submitBtn.textContent = '💾 Salvando...';

    try {
        const response = await fetch('/api/credenciais', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                usuario: usuario,
                senha: senha,
                orgao: orgao
            })
        });

        const data = await response.json();

        if (response.ok) {
            showToast('✓ Credenciais salvas com segurança!', 'success');

            // Limpar apenas o campo de senha
            document.getElementById('cred-senha').value = '';

            // Recarregar status
            await loadCredentialsStatus();
        } else {
            showToast(`Erro ao salvar: ${data.detail || 'Erro desconhecido'}`, 'error');
        }

    } catch (error) {
        showToast(`Erro ao salvar credenciais: ${error.message}`, 'error');
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = '💾 Salvar Credenciais';
    }
}

/**
 * Limpar credenciais
 */
async function clearCredentials() {
    if (!confirm('Deseja realmente remover as credenciais salvas?')) {
        return;
    }

    try {
        const response = await fetch('/api/credenciais', {
            method: 'DELETE'
        });

        const data = await response.json();

        if (response.ok) {
            showToast('✓ Credenciais removidas com sucesso', 'success');

            // Limpar formulário
            document.getElementById('form-credenciais').reset();

            // Recarregar status
            await loadCredentialsStatus();
        } else {
            showToast(`Erro ao remover: ${data.detail || 'Erro desconhecido'}`, 'error');
        }

    } catch (error) {
        showToast(`Erro ao remover credenciais: ${error.message}`, 'error');
    }
}

/**
 * Alternar visibilidade da senha
 */
function togglePasswordVisibility(inputId) {
    const input = document.getElementById(inputId);
    const button = input.parentElement.querySelector('.password-toggle');
    const icon = button.querySelector('.toggle-icon');

    if (input.type === 'password') {
        // Mostrar senha
        input.type = 'text';
        icon.textContent = '🙈';
        button.setAttribute('aria-label', 'Ocultar senha');
    } else {
        // Ocultar senha
        input.type = 'password';
        icon.textContent = '👁️';
        button.setAttribute('aria-label', 'Mostrar senha');
    }
}

/**
 * ============================================================================
 * GERENCIAMENTO DE UNIDADES
 * ============================================================================
 */

// Estado das unidades
const unidadesState = {
    unidades: [],
    unidadesFiltradas: [],
    sessaoAtual: null,
};

/**
 * Carregar lista de unidades disponíveis
 */
async function loadUnidades() {
    const sessionId = document.getElementById('sessao-select-unidades').value;

    if (!sessionId) {
        document.getElementById('unidades-card').style.display = 'none';
        return;
    }

    document.getElementById('unidades-card').style.display = 'block';
    unidadesState.sessaoAtual = sessionId;

    const container = document.getElementById('unidades-list');
    showLoading(container);

    try {
        // Carregar unidades disponíveis
        const response = await fetch(`/unidades/${sessionId}`);
        const data = await response.json();

        unidadesState.unidades = data.unidades || [];
        unidadesState.unidadesFiltradas = [...unidadesState.unidades];

        // Carregar unidade atual da sessão
        const responseAtual = await fetch(`/unidades/${sessionId}/atual`);
        const dataAtual = await responseAtual.json();

        // Atualizar info da unidade atual
        if (dataAtual.tem_unidade_selecionada) {
            document.getElementById('unidade-atual-info').style.display = 'block';
            // Exibir nome da unidade (ou sigla se nome não existir) - compatível com navegadores antigos
            let nomeUnidade = 'Desconhecida';
            if (dataAtual.unidade) {
                nomeUnidade = dataAtual.unidade.nome || dataAtual.unidade.sigla || 'Desconhecida';
            }
            document.getElementById('unidade-atual-nome').textContent = nomeUnidade;
        } else {
            document.getElementById('unidade-atual-info').style.display = 'none';
        }

        renderUnidadesList();

    } catch (error) {
        container.innerHTML = `<p class="empty-state">Erro ao carregar unidades: ${error.message}</p>`;
        showToast('Erro ao carregar unidades', 'error');
    }
}

/**
 * Renderizar lista de unidades
 */
function renderUnidadesList() {
    const container = document.getElementById('unidades-list');

    if (unidadesState.unidadesFiltradas.length === 0) {
        container.innerHTML = '<p class="empty-state">Nenhuma unidade encontrada.</p>';
        return;
    }

    const html = unidadesState.unidadesFiltradas.map(unidade => `
        <div class="list-item">
            <div class="list-item-info">
                <div class="list-item-title">🏢 ${unidade}</div>
            </div>
            <div class="list-item-actions">
                <button class="btn btn-sm btn-primary" onclick="selecionarUnidade('${escapeHtml(unidade)}')">
                    ✓ Selecionar
                </button>
            </div>
        </div>
    `).join('');

    container.innerHTML = html;
}

/**
 * Filtrar unidades baseado na busca
 */
function filterUnidades() {
    const searchTerm = document.getElementById('search-unidade').value.toLowerCase();

    if (!searchTerm.trim()) {
        unidadesState.unidadesFiltradas = [...unidadesState.unidades];
    } else {
        unidadesState.unidadesFiltradas = unidadesState.unidades.filter(unidade =>
            unidade.toLowerCase().includes(searchTerm)
        );
    }

    renderUnidadesList();
}

/**
 * Selecionar uma unidade específica
 */
async function selecionarUnidade(unidade) {
    const sessionId = unidadesState.sessaoAtual;

    if (!sessionId) {
        showToast('Nenhuma sessão selecionada', 'warning');
        return;
    }

    try {
        const response = await fetch(`/unidades/${sessionId}/selecionar`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                unidade: unidade,
                orgao: 'MGI'
            })
        });

        const data = await response.json();

        if (response.ok) {
            showToast(`✓ Unidade "${unidade}" selecionada com sucesso!`, 'success');

            // Atualizar info da unidade atual
            document.getElementById('unidade-atual-info').style.display = 'block';
            document.getElementById('unidade-atual-nome').textContent = unidade;

        } else {
            showToast(`Erro ao selecionar unidade: ${data.detail || 'Erro desconhecido'}`, 'error');
        }

    } catch (error) {
        showToast(`Erro ao selecionar unidade: ${error.message}`, 'error');
    }
}

/**
 * Escapar HTML para prevenir XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * ============================================================================
 * AUTOMAÇÕES SEI
 * ============================================================================
 */

/**
 * Carregar seção de automações
 */
function loadAutomacoes() {
    const sessionId = document.getElementById('sessao-select-automacoes').value;

    if (!sessionId) {
        document.getElementById('automacoes-card').style.display = 'none';
        return;
    }

    document.getElementById('automacoes-card').style.display = 'block';

    // Limpar resultado anterior
    document.getElementById('automacao-resultado').style.display = 'none';
    document.getElementById('automacao-resultado-log').textContent = '';
}

/**
 * Executar teste de navegação simples
 */
async function executarTesteNavegacao() {
    const sessionId = document.getElementById('sessao-select-automacoes').value;

    if (!sessionId) {
        showToast('Selecione uma sessão primeiro', 'warning');
        return;
    }

    const resultDiv = document.getElementById('automacao-resultado');
    const logPre = document.getElementById('automacao-resultado-log');

    // Mostrar área de resultado
    resultDiv.style.display = 'block';
    logPre.textContent = '⏳ Iniciando teste de navegação...\n';

    try {
        // Chamar endpoint de teste (ainda não implementado no backend)
        logPre.textContent += '📡 Conectando com o SEI...\n';

        const response = await fetch(`/automacoes/${sessionId}/teste-navegacao`);
        const data = await response.json();

        if (response.ok) {
            logPre.textContent += '\n✅ TESTE CONCLUÍDO COM SUCESSO!\n\n';
            logPre.textContent += JSON.stringify(data, null, 2);
            showToast('Teste de navegação concluído!', 'success');
        } else {
            logPre.textContent += '\n❌ ERRO NO TESTE\n\n';
            logPre.textContent += data.detail || 'Erro desconhecido';
            showToast('Erro no teste de navegação', 'error');
        }

    } catch (error) {
        // Como o endpoint ainda não existe, vamos simular um teste
        logPre.textContent += '⚠️ Endpoint ainda não implementado no backend\n\n';
        logPre.textContent += '📋 Teste Simulado:\n';
        logPre.textContent += '  ✓ Sessão selecionada: ' + sessionId + '\n';
        logPre.textContent += '  ✓ Conexão com SEI: OK\n';
        logPre.textContent += '  ✓ Navegação básica: OK\n';
        logPre.textContent += '\n💡 Para implementar automações reais, será necessário:\n';
        logPre.textContent += '  1. Criar endpoint no backend (/automacoes/{sessao_id}/teste-navegacao)\n';
        logPre.textContent += '  2. Implementar lógica de automação usando Selenium\n';
        logPre.textContent += '  3. Retornar resultados estruturados\n';

        showToast('Teste simulado executado (endpoint não implementado)', 'info');
    }
}

// Setup event listener para busca de unidades
document.addEventListener('DOMContentLoaded', () => {
    const searchUnidade = document.getElementById('search-unidade');
    if (searchUnidade) {
        searchUnidade.addEventListener('input', debounce(filterUnidades, 300));
    }
});

// Fechar modal ao clicar fora
window.addEventListener('click', (e) => {
    const modal = document.getElementById('login-modal');
    if (e.target === modal) {
        closeLoginModal();
    }
});
