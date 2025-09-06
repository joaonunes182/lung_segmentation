#!/usr/bin/env python3
"""
Script simplificado para converter um único DICOM para JPG com segmentação
"""

import os
import sys
import numpy as np
import SimpleITK as sitk
from PIL import Image
from lungmask import LMInferer, utils

def process_single_dicom(dicom_path, output_folder, model_name="R231"):
    """
    Processa um único arquivo DICOM e gera imagem JPG com segmentação
    """
    
    # Criar pasta de saída se não existir
    os.makedirs(output_folder, exist_ok=True)
    
    print(f"Processando: {os.path.basename(dicom_path)}")
    
    try:
        # Carregar imagem DICOM
        input_image = utils.load_input_image(dicom_path)
        image_array = sitk.GetArrayFromImage(input_image)
        
        print(f"Dimensões da imagem: {image_array.shape}")
        
        # Determinar qual slice usar
        if len(image_array.shape) == 3:
            # Para volumes 3D, usar o slice do meio
            slice_idx = image_array.shape[0] // 2
            image_2d = image_array[slice_idx]  # pyright: ignore[reportAny]
            print(f"Usando slice {slice_idx} de {image_array.shape[0]}")
        else:
            # Para imagens 2D
            image_2d = image_array
            slice_idx = 0
        
        # Normalizar para visualização
        image_2d = np.clip(image_2d, -1000, 1000)
        image_2d = ((image_2d + 1000) / 2000 * 255).astype(np.uint8)
        
        # Realizar segmentação
        print("Realizando segmentação...")
        inferer = LMInferer(modelname=model_name)
        
        if len(image_array.shape) == 3:
            # Processar volume 3D completo
            mask = inferer.apply(input_image)
            mask_2d = mask[slice_idx] if len(mask.shape) == 3 else mask
        else:
            # Processar imagem 2D
            image_3d = np.expand_dims(image_array, axis=0)
            image_3d_sitk = sitk.GetImageFromArray(image_3d)
            mask = inferer.apply(image_3d_sitk)
            mask_2d = mask[0] if len(mask.shape) == 3 else mask
        
        # Criar imagens
        base_name = os.path.splitext(os.path.basename(dicom_path))[0]
        
        # Imagem original
        original_img = Image.fromarray(image_2d, mode='L')
        original_path = os.path.join(output_folder, f"{base_name}_original.jpg")
        original_img.save(original_path)
        
        # Imagem com segmentação colorida
        colored = np.stack([image_2d] * 3, axis=-1)
        colored[mask_2d == 1] = [255, 0, 0]    # Pulmão direito - vermelho
        colored[mask_2d == 2] = [0, 0, 255]    # Pulmão esquerdo - azul
        
        segmented_img = Image.fromarray(colored.astype(np.uint8))
        segmented_path = os.path.join(output_folder, f"{base_name}_segmented.jpg")
        segmented_img.save(segmented_path)
        
        # Overlay translúcido
        original_rgb = Image.fromarray(np.stack([image_2d]*3, axis=-1).astype(np.uint8))
        overlay = Image.blend(original_rgb, segmented_img, 0.4)
        overlay_path = os.path.join(output_folder, f"{base_name}_overlay.jpg")
        overlay.save(overlay_path)
        
        print(f"✓ Processado com sucesso!")
        print(f"  Original: {original_path}")
        print(f"  Segmentado: {segmented_path}")
        print(f"  Overlay: {overlay_path}")
        
        return True
        
    except Exception as e:
        print(f"✗ Erro ao processar {dicom_path}: {str(e)}")
        return False

def list_dicom_files(folder):
    """
    Lista todos os arquivos DICOM em uma pasta
    """
    dicom_files = []
    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.lower().endswith('.dcm'):
                full_path = os.path.join(root, file)
                dicom_files.append(full_path)
    
    return sorted(dicom_files)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Processar um único DICOM para JPG")
    parser.add_argument("input", help="Caminho para arquivo DICOM")
    parser.add_argument("--output", default="jpg_results", 
                       help="Pasta de saída (padrão: jpg_results)")
    parser.add_argument("--model", default="R231", 
                       choices=["R231", "LTRCLobes", "R231CovidWeb"],
                       help="Modelo de segmentação")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print("Arquivo não encontrado! Listando DICOMs disponíveis:")
        dicom_files = list_dicom_files("dicom")
        for i, file in enumerate(dicom_files, 1):
            print(f"{i}. {os.path.basename(file)}")
        
        if dicom_files:
            choice = input("\nDigite o número do arquivo para processar (ou 'q' para sair): ")
            if choice.isdigit() and 1 <= int(choice) <= len(dicom_files):
                args.input = dicom_files[int(choice) - 1]
            elif choice.lower() != 'q':
                print("Opção inválida")
                sys.exit(1)
        else:
            print("Nenhum arquivo DICOM encontrado na pasta 'dicom/'")
            sys.exit(1)
    
    process_single_dicom(args.input, args.output, args.model)