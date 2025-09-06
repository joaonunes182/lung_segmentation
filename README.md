# 🫁 Segmentação Pulmonar CT

Sistema completo para segmentação automática de pulmões em exames de tomografia computadorizada (CT) usando redes neurais U-Net treinadas.

## 📋 Índice

- [Visão Geral](#visão-geral)
- [Modelos Disponíveis](#modelos-disponíveis)
- [Instalação](#instalação)
- [Como Usar](#como-usar)
- [Scripts Principais](#scripts-principais)
- [Estrutura de Arquivos](#estrutura-de-arquivos)
- [Exemplos de Uso](#exemplos-de-uso)
- [Resultados](#resultados)
- [Solução de Problemas](#solução-de-problemas)

## 🎯 Visão Geral

Este projeto fornece ferramentas para:
- **Segmentação automática** de pulmões em exames CT
- **Processamento em lote** de múltiplos slices DICOM
- **Visualização clara** com overlays coloridos
- **Organização automática** dos resultados

## 🤖 Modelos Disponíveis

| Modelo | Descrição | Uso Recomendado |
|--------|-----------|-----------------|
| **R231** (Padrão) | Segmentação direita/esquerda, inclui áreas densas | Uso geral, casos complexos |
| **LTRCLobes** | Segmentação por lobos pulmonares | Análise detalhada de lobos |
| **R231CovidWeb** | Otimizado para COVID-19 | Casos de COVID-19 |

## 🚀 Instalação

### Requisitos
- Python 3.8 ou superior
- CUDA (opcional, mas recomendado para GPU)

### Instalação das Dependências
```bash
pip install -r requirements.txt
```

### Instalação do Lungmask
```bash
pip install lungmask
```

## 📖 Como Usar

### 1. Preparar seus DICOMs
Coloque todos os arquivos `.dcm` em uma pasta organizada.

### 2. Escolher o script adequado

#### Para processamento em lote (recomendado)
```bash
python lung_segmentation_batch.py --input "caminho/dos/dicoms" --output "resultados" --model R231
```

#### Para processamento único
```bash
python lung_segmentation_2d.py --input "exame.dcm" --output "resultado_unico" --model R231
```

## 📁 Scripts Principais

### 🔄 `lung_segmentation_batch.py`
**Mais completo e recomendado**
- Processa todos os slices de um volume CT
- Organiza resultados em pastas separadas
- Usa CUDA automaticamente (se disponível)
- Mantém sequência correta dos slices

**Parâmetros:**
- `--input`: Pasta com arquivos DICOM
- `--output`: Pasta para resultados
- `--model`: Modelo de segmentação (R231, LTRCLobes, R231CovidWeb)

### 📊 `lung_segmentation_2d.py`
Para processamento de volume único.
- Processa o maior volume encontrado
- Gera 3 imagens representativas
- Ideal para testes rápidos

### ⚡ `dicom_to_jpg.py`
**[LEGADO]** - Não recomendado. Os scripts acima são mais completos.

## 📂 Estrutura de Arquivos

```
lungmask/
├── 📁 264032-115/           # Exemplo de dados DICOM
├── 📁 segmented_slices_organized/  # Resultados processados
│   ├── 📁 original/        # Imagens originais em JPG
│   ├── 📁 segmented/         # Máscaras de segmentação coloridas
│   └── 📁 overlay/           # Imagens com overlay de segmentação
├── 📄 lung_segmentation_batch.py   # Script principal
├── 📄 lung_segmentation_2d.py      # Script para volume único
├── 📄 dicom_to_jpg.py       # Script legado (não usar)
├── 📄 requirements.txt        # Dependências
└── 📄 README.md            # Este arquivo
```

## 🎯 Exemplos de Uso

### Exemplo 1: Processar pasta completa
```bash
# Processar todos os DICOMs na pasta 264032-115
python lung_segmentation_batch.py --input "264032-115" --output "resultados_exame" --model R231
```

### Exemplo 2: Usar modelo específico
```bash
# Para análise detalhada de lobos
python lung_segmentation_batch.py --input "dados_ct" --output "resultados_lobos" --model LTRCLobes

# Para casos de COVID-19
python lung_segmentation_batch.py --input "dados_covid" --output "resultados_covid" --model R231CovidWeb
```

### Exemplo 3: Processar arquivo único
```bash
python lung_segmentation_2d.py --input "exame_unico.dcm" --output "resultado_rapido"
```

## 📊 Resultados

Após processamento, você terá:

### Para `lung_segmentation_batch.py`:
- **original/**: Imagens em tons de cinza
- **segmented/**: Máscaras coloridas (vermelho=pulmão direito, azul=pulmão esquerdo)
- **overlay/**: Combinação das duas anteriores

### Para `lung_segmentation_2d.py`:
- `_original.jpg`: Slice representativo
- `_segmented.jpg`: Segmentação colorida
- `_overlay.jpg`: Imagem com overlay

## 🎨 Visualização das Cores

- 🔴 **Vermelho**: Pulmão direito
- 🔵 **Azul**: Pulmão esquerdo
- ⚫ **Preto**: Áreas não pulmonares

## 🔧 Solução de Problemas

### Erro: "CUDA não disponível"
- O script continuará usando CPU automaticamente
- Para melhor performance, instale CUDA Toolkit

### Erro: "Arquivos DICOM não encontrados"
- Verifique se os arquivos têm extensão `.dcm`
- Confirme o caminho da pasta

### Erro: "Memória insuficiente"
- Tente processar em lotes menores
- Use `--model R231` (mais leve)

## 📋 Comandos Úteis

### Verificar instalação
```bash
python -c "import lungmask; print('Lungmask instalado com sucesso!')"
```

### Testar GPU
```bash
python -c "import torch; print(f'CUDA disponível: {torch.cuda.is_available()}')"
```

### Listar modelos disponíveis
```bash
python -c "from lungmask.mask import MODEL_URLS; print('Modelos:', list(MODEL_URLS.keys()))"
```

## 📞 Suporte

Para dúvidas ou problemas:
1. Verifique os logs no terminal
2. Confirme se todos os arquivos DICOM são válidos
3. Teste com um pequeno conjunto primeiro

## 📝 Notas Importantes

- **Processamento GPU**: Usa CUDA automaticamente quando disponível
- **Organização**: Mantém a sequência temporal dos slices
- **Formato**: Suporta DICOM padrão de tomografia
- **Performance**: Processa ~100 slices por minuto (GPU)