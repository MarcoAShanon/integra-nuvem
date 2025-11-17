/**
 * INTEGRA-NUVEM - API Client
 * ==========================
 * Cliente JavaScript para comunicação com a API REST do INTEGRA-NUVEM
 */

class IntegraNuvemAPI {
    constructor(baseURL = '') {
        this.baseURL = baseURL || window.location.origin;
        this.sessionId = null;
    }

    /**
     * Fazer requisição HTTP
     */
    async request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;

        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
            },
        };

        const config = { ...defaultOptions, ...options };

        try {
            const response = await fetch(url, config);
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || `HTTP ${response.status}`);
            }

            return data;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }

    /**
     * Fazer login no SEI
     */
    async login(usuario, senha, orgao = 'MGI') {
        try {
            const data = await this.request('/login', {
                method: 'POST',
                body: JSON.stringify({ usuario, senha, orgao }),
            });

            this.sessionId = data.sessao_id;
            return data;
        } catch (error) {
            throw new Error(`Erro no login: ${error.message}`);
        }
    }

    /**
     * Obter status da sessão
     */
    async getSessionStatus(sessionId = null) {
        const id = sessionId || this.sessionId;
        if (!id) throw new Error('Sessão não iniciada');

        return await this.request(`/status/${id}`);
    }

    /**
     * Listar processos
     */
    async listProcessos(sessionId = null) {
        const id = sessionId || this.sessionId;
        if (!id) throw new Error('Sessão não iniciada');

        return await this.request(`/processos/${id}`);
    }

    /**
     * Contar processos
     */
    async countProcessos(sessionId = null) {
        const id = sessionId || this.sessionId;
        if (!id) throw new Error('Sessão não iniciada');

        return await this.request(`/processos/${id}/contar`);
    }

    /**
     * Obter estatísticas de processos (mais rápido que listar todos)
     */
    async getProcessosEstatisticas(sessionId = null, forceRefresh = false) {
        const id = sessionId || this.sessionId;
        if (!id) throw new Error('Sessão não iniciada');

        const url = forceRefresh
            ? `/processos/${id}/estatisticas?force_refresh=true`
            : `/processos/${id}/estatisticas`;

        return await this.request(url);
    }

    /**
     * Buscar processo específico
     */
    async searchProcesso(numeroProcesso, sessionId = null) {
        const id = sessionId || this.sessionId;
        if (!id) throw new Error('Sessão não iniciada');

        return await this.request(`/processos/${id}/buscar/${numeroProcesso}`, {
            method: 'POST',
        });
    }

    /**
     * Listar todas as sessões ativas
     */
    async listSessions() {
        return await this.request('/sessoes');
    }

    /**
     * Fazer logout
     */
    async logout(sessionId = null) {
        const id = sessionId || this.sessionId;
        if (!id) throw new Error('Sessão não iniciada');

        const data = await this.request(`/logout/${id}`, {
            method: 'POST',
        });

        if (id === this.sessionId) {
            this.sessionId = null;
        }

        return data;
    }

    /**
     * Verificar saúde da API
     */
    async healthCheck() {
        try {
            const response = await fetch(`${this.baseURL}/`);
            return response.ok;
        } catch (error) {
            return false;
        }
    }
}

// Instância global da API
const api = new IntegraNuvemAPI();

// Exportar para uso global
if (typeof window !== 'undefined') {
    window.IntegraNuvemAPI = IntegraNuvemAPI;
    window.api = api;
}
