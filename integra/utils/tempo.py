# -*- coding: utf-8 -*-
"""
Módulo para gerenciamento de tempos e delays otimizados.
"""
import random
import time
from typing import Optional, Tuple


class TempoAleatorio:
    """Gerencia tempos aleatórios para simular comportamento humano."""
    
    # Configurações padrão em segundos
    MIN_TEMPO = 0.3
    MAX_TEMPO = 1.0
    
    def __init__(
        self, 
        min_tempo: float = MIN_TEMPO, 
        max_tempo: float = MAX_TEMPO
    ):
        """
        Inicializa o gerador de tempos aleatórios.
        
        Args:
            min_tempo: Tempo mínimo em segundos
            max_tempo: Tempo máximo em segundos
        """
        self.min_tempo = min_tempo
        self.max_tempo = max_tempo
    
    def tempo_aleatorio(self) -> float:
        """
        Retorna um tempo aleatório entre min e max.
        
        Returns:
            float: Tempo em segundos
        """
        return random.uniform(self.min_tempo, self.max_tempo)
    
    def aguardar(self, tempo_fixo: Optional[float] = None):
        """
        Aguarda por um tempo determinado ou aleatório.
        
        Args:
            tempo_fixo: Se fornecido, aguarda este tempo exato
        """
        tempo = tempo_fixo if tempo_fixo is not None else self.tempo_aleatorio()
        time.sleep(tempo)
    
    def aguardar_intervalo(
        self, 
        min_custom: float, 
        max_custom: float
    ) -> float:
        """
        Aguarda um tempo aleatório em intervalo customizado.
        
        Args:
            min_custom: Tempo mínimo customizado
            max_custom: Tempo máximo customizado
            
        Returns:
            float: Tempo aguardado
        """
        tempo = random.uniform(min_custom, max_custom)
        time.sleep(tempo)
        return tempo
    
    @staticmethod
    def aguardar_com_callback(
        tempo: float, 
        callback=None, 
        intervalo_callback: float = 0.5
    ):
        """
        Aguarda com possibilidade de executar callback.
        
        Args:
            tempo: Tempo total a aguardar
            callback: Função a executar durante espera
            intervalo_callback: Intervalo entre callbacks
        """
        tempo_decorrido = 0
        while tempo_decorrido < tempo:
            intervalo = min(intervalo_callback, tempo - tempo_decorrido)
            time.sleep(intervalo)
            tempo_decorrido += intervalo
            
            if callback and tempo_decorrido < tempo:
                callback(tempo_decorrido, tempo)