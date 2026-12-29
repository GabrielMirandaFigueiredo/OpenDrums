#!/usr/bin/env python3
"""Cache compartilhado de medições de stems (Zico, 28/12/2026).

O piloto mediu 6.019 arquivos em 32min15s e guardou cache local; as frentes
seguintes remediaram sem compartilhar. Este cache é único para todos os
conversores: chave = caminho absoluto + tamanho + mtime_ns (+ sha256 quando
já conhecido). Medição (pico/RMS/DC/duração) de arquivo inalterado nunca é
refeita; arquivo alterado invalida sozinho pela chave.

Uso como biblioteca:
  from cache_medicoes import CacheMedicoes
  cache = CacheMedicoes()
  m = cache.obter(caminho)          # dict ou None
  cache.guardar(caminho, medicao)   # persiste em JSON ao lado da conversão
"""
import json, os, threading

PADRAO = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      "cache-medicoes.json")


class CacheMedicoes:
    def __init__(self, caminho=PADRAO):
        self.caminho = caminho
        self._lock = threading.Lock()
        try:
            with open(caminho) as fh:
                self._dados = json.load(fh)
        except (OSError, ValueError):
            self._dados = {}

    @staticmethod
    def _chave(caminho):
        st = os.stat(caminho)
        return f"{os.path.abspath(caminho)}|{st.st_size}|{st.st_mtime_ns}"

    def obter(self, caminho):
        return self._dados.get(self._chave(caminho))

    def guardar(self, caminho, medicao):
        with self._lock:
            self._dados[self._chave(caminho)] = medicao
            tmp = self.caminho + ".tmp"
            with open(tmp, "w") as fh:
                json.dump(self._dados, fh)
            os.replace(tmp, self.caminho)

    def __len__(self):
        return len(self._dados)
