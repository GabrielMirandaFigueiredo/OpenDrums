#pragma once

#include <juce_gui_basics/juce_gui_basics.h>

// Check for Updates + Donate do OpenDrums (padrao Mr. M). A logica pura
// (versoes, parse, asset, URLs permitidas) fica em UpdateChecker.h e e
// testada sem rede; aqui fica a parte JUCE: thread de rede com timeout,
// dialogos e download com progresso. Nada roda em background por conta
// propria: so no clique dos botoes da tela Settings.
namespace od::updateui {

// Versao atual do plugin: OPENDRUMS_VERSION_STRING vem do
// project(... VERSION) do CMake (processor/interface); fallback p/
// JucePlugin_VersionString/JUCE_APPLICATION_VERSION_STRING.
const char* currentVersion();

// Botao "Donate": abre a secao de apoio (#apoio, Pix/Revolut) da pagina
// oficial no navegador padrao. Sem dado de pagamento no plugin.
void openDonatePage();

// Clique em "Check for Updates": consulta a release mais recente no
// GitHub (thread separada, timeout curto), compara com a versao atual e
// mostra o dialogo adequado (atualizado / nova versao com Baixar-Depois /
// erro de rede). parent ancora os dialogos; button (opcional) mostra
// "Verificando..." e fica desabilitado durante a consulta. Clique duplo
// enquanto verifica e ignorado.
void checkForUpdates(juce::Component* parent, juce::TextButton* button);

}  // namespace od::updateui
