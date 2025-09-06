#!/usr/bin/env python3
"""
Script para validar a qualidade das segmentações pulmonares com detecção flexível de cores
"""

import os
import sys
import numpy as np
from PIL import Image
import matplotlib.pyplot as plt
import json
from datetime import datetime

def validar_segmentacao_flexivel(pasta_segmentada, pasta_original=None, pasta_overlay=None, 
                                tolerancia_vermelho=50, tolerancia_azul=50, output_report=None):
    """
    Valida a qualidade das segmentações com detecção flexível de cores
    """
    
    if output_report is None:
        output_report = os.path.join(os.path.dirname(pasta_segmentada), "relatorio_segmentacao_flexivel.json")
    
    # Listar arquivos segmentados
    arquivos_segmentados = [f for f in os.listdir(pasta_segmentada) if f.endswith('.jpg')]
    arquivos_segmentados.sort()
    
    print(f"Total de arquivos segmentados: {len(arquivos_segmentados)}")
    
    # Análise detalhada
    resultados = {
        "data_analise": datetime.now().isoformat(),
        "total_slices": len(arquivos_segmentados),
        "slices_com_pulmao": 0,
        "slices_sem_pulmao": 0,
        "porcentagem_com_pulmao": 0,
        "detalhes_slices": [],
        "intervalos_pulmonares": [],
        "estatisticas": {},
        "configuracao": {
            "tolerancia_vermelho": tolerancia_vermelho,
            "tolerancia_azul": tolerancia_azul
        }
    }
    
    intervalo_atual = None
    
    for arquivo in arquivos_segmentados:
        caminho_segmentado = os.path.join(pasta_segmentada, arquivo)
        
        try:
            # Carregar imagem segmentada
            img = Image.open(caminho_segmentado)
            img_array = np.array(img)
            
            # Verificar se a imagem tem 3 canais
            if len(img_array.shape) != 3 or img_array.shape[2] < 3:
                print(f"Aviso: {arquivo} não é uma imagem RGB colorida")
                continue
            
            # Detecção flexível de vermelho (R alto, G baixo, B baixo)
            mask_vermelho = (
                (img_array[:, :, 0] >= (255 - tolerancia_vermelho)) &  # R alto
                (img_array[:, :, 1] <= tolerancia_vermelho) &        # G baixo
                (img_array[:, :, 2] <= tolerancia_vermelho)           # B baixo
            )
            
            # Detecção flexível de azul (R baixo, G baixo, B alto)
            mask_azul = (
                (img_array[:, :, 0] <= tolerancia_azul) &            # R baixo
                (img_array[:, :, 1] <= tolerancia_azul) &            # G baixo
                (img_array[:, :, 2] >= (255 - tolerancia_azul))      # B alto
            )
            
            # Contar pixels
            pixels_vermelhos = int(np.sum(mask_vermelho))
            pixels_azuis = int(np.sum(mask_azul))
            
            # Determinar presença baseado em contagem mínima de pixels
            tem_vermelho = bool(pixels_vermelhos > 10)  # Mínimo 10 pixels vermelhos
            tem_azul = bool(pixels_azuis > 10)          # Mínimo 10 pixels azuis
            
            tem_pulmao = bool(tem_vermelho or tem_azul)
            
            # Extrair número do slice
            try:
                num_slice = int(arquivo.split('_')[1].split('.')[0])
            except:
                num_slice = arquivo
            
            # Registrar resultado
            slice_info = {
                "arquivo": arquivo,
                "numero": int(num_slice),
                "tem_pulmao": bool(tem_pulmao),
                "tem_pulmao_direito": bool(tem_vermelho),
                "tem_pulmao_esquerdo": bool(tem_azul),
                "pixels_vermelhos": int(pixels_vermelhos),
                "pixels_azuis": int(pixels_azuis)
            }
            
            resultados["detalhes_slices"].append(slice_info)
            
            if tem_pulmao:
                resultados["slices_com_pulmao"] += 1
                
                # Gerenciar intervalos
                if intervalo_atual is None:
                    intervalo_atual = {"inicio": int(num_slice), "fim": int(num_slice)}
                else:
                    intervalo_atual["fim"] = int(num_slice)
            else:
                resultados["slices_sem_pulmao"] += 1
                
                # Finalizar intervalo anterior
                if intervalo_atual is not None:
                    resultados["intervalos_pulmonares"].append(intervalo_atual)
                    intervalo_atual = None
                    
        except Exception as e:
            print(f"Erro ao processar {arquivo}: {str(e)}")
            continue
    
    # Finalizar último intervalo
    if intervalo_atual is not None:
        resultados["intervalos_pulmonares"].append(intervalo_atual)
    
    # Calcular estatísticas
    total = resultados["total_slices"]
    if total > 0:
        resultados["porcentagem_com_pulmao"] = float((resultados["slices_com_pulmao"] / total) * 100)
    
    # Encontrar slice médio com pulmão
    slices_com_pulmao_nums = [s["numero"] for s in resultados["detalhes_slices"] if s["tem_pulmao"]]
    if slices_com_pulmao_nums:
        resultados["estatisticas"]["slice_medio_pulmonar"] = int(np.median(slices_com_pulmao_nums))
        resultados["estatisticas"]["slice_inicial_pulmonar"] = int(min(slices_com_pulmao_nums))
        resultados["estatisticas"]["slice_final_pulmonar"] = int(max(slices_com_pulmao_nums))
    
    # Salvar relatório
    with open(output_report, 'w', encoding='utf-8') as f:
        json.dump(resultados, f, indent=2, ensure_ascii=False)
    
    # Gerar visualização
    gerar_visualizacao_flexivel(resultados, pasta_segmentada)
    
    # Imprimir resumo
    print("\n" + "="*60)
    print("📊 RELATÓRIO DE SEGMENTAÇÃO PULMONAR (DETECÇÃO FLEXÍVEL)")
    print("="*60)
    print(f"Total de slices: {resultados['total_slices']}")
    print(f"Slices com pulmão: {resultados['slices_com_pulmao']}")
    print(f"Slices sem pulmão: {resultados['slices_sem_pulmao']}")
    print(f"Porcentagem com pulmão: {resultados['porcentagem_com_pulmao']:.1f}%")
    print(f"Tolerância vermelho: {tolerancia_vermelho}")
    print(f"Tolerância azul: {tolerancia_azul}")
    
    if resultados["intervalos_pulmonares"]:
        print("\n📍 Intervalos com pulmão:")
        for intervalo in resultados["intervalos_pulmonares"]:
            print(f"  - Slices {intervalo['inicio']} até {intervalo['fim']} ({intervalo['fim'] - intervalo['inicio'] + 1} slices)")
    
    if resultados["estatisticas"]:
        print(f"\n📈 Estatísticas:")
        if "slice_inicial_pulmonar" in resultados["estatisticas"]:
            print(f"  - Slice inicial com pulmão: {resultados['estatisticas']['slice_inicial_pulmonar']}")
            print(f"  - Slice final com pulmão: {resultados['estatisticas']['slice_final_pulmonar']}")
            print(f"  - Slice médio com pulmão: {resultados['estatisticas']['slice_medio_pulmonar']:.0f}")
    
    print(f"\n📋 Relatório salvo em: {output_report}")
    
    return resultados

def gerar_visualizacao_flexivel(resultados, pasta_segmentada):

    x = [s["numero"] for s in resultados["detalhes_slices"]]
    y = [1 if s["tem_pulmao"] else 0 for s in resultados["detalhes_slices"]]

    plt.figure(figsize=(18, 8))
    
    # Plotar presença de pulmão
    plt.subplot(2, 2, 1)
    plt.plot(x, y, 'b-', linewidth=2, label='Presença de Pulmão')
    plt.scatter(x, y, c=y, cmap='RdYlGn', s=20)
    plt.title('Presença de Pulmão por Slice')
    plt.xlabel('Número do Slice')
    plt.ylabel('Presença de Pulmão (1=Sim, 0=Não)')
    plt.grid(True, alpha=0.3)
    plt.ylim(-0.1, 1.1)
    
    # Histograma
    plt.subplot(2, 2, 2)
    if [s["numero"] for s in resultados["detalhes_slices"] if s["tem_pulmao"]]:
        plt.hist([s["numero"] for s in resultados["detalhes_slices"] if s["tem_pulmao"]], 
                 bins=20, alpha=0.7, color='green', edgecolor='black')
    plt.title('Distribuição de Slices com Pulmão')
    plt.xlabel('Número do Slice')
    plt.ylabel('Frequência')
    plt.grid(True, alpha=0.3)
    
    # Gráfico de pixels por cor
    plt.subplot(2, 2, 3)
    vermelhos = [s["pixels_vermelhos"] for s in resultados["detalhes_slices"]]
    azuis = [s["pixels_azuis"] for s in resultados["detalhes_slices"]]
    plt.plot(x, vermelhos, 'r-', label='Pixels Vermelhos', alpha=0.7)
    plt.plot(x, azuis, 'b-', label='Pixels Azuis', alpha=0.7)
    plt.title('Contagem de Pixels por Cor')
    plt.xlabel('Número do Slice')
    plt.ylabel('Quantidade de Pixels')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # Gráfico de dispersão
    plt.subplot(2, 2, 4)
    plt.scatter(vermelhos, azuis, alpha=0.6)
    plt.xlabel('Pixels Vermelhos')
    plt.ylabel('Pixels Azuis')
    plt.title('Relação entre Pixels Vermelhos e Azuis')
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # Salvar gráfico
    grafico_path = os.path.join(os.path.dirname(pasta_segmentada), "analise_segmentacao_flexivel.png")
    plt.savefig(grafico_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"📊 Gráfico salvo em: {grafico_path}")

def main():
    if len(sys.argv) < 2:
        print("Uso: python validar_segmentacao_flexivel.py <pasta_segmentada> [tolerancia_vermelho] [tolerancia_azul]")
        print("Exemplo: python validar_segmentacao_flexivel.py resultados_11111_covid/segmented 30 30")
        return
    
    pasta_segmentada = sys.argv[1]
    tolerancia_vermelho = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    tolerancia_azul = int(sys.argv[3]) if len(sys.argv) > 3 else 50
    
    if not os.path.exists(pasta_segmentada):
        print(f"Erro: Pasta {pasta_segmentada} não encontrada!")
        return
    
    validar_segmentacao_flexivel(pasta_segmentada, 
                               tolerancia_vermelho=tolerancia_vermelho, 
                               tolerancia_azul=tolerancia_azul)

if __name__ == "__main__":
    main()