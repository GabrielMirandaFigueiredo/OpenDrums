#!/usr/bin/env python3
"""Conferencia da biblioteca: delega ao QA musical (contagens, MIDI,
clones, notas fora do mapa, assinaturas de genero)."""
import os, runpy
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            'qa_musical.py'), run_name='__main__')
