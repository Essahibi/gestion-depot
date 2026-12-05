import pandas as pd
import re

raw_data = """
 Interrupteur simple allumage MUSIK 	 MUSIK INGELEC 	 APPAREILLAGE 	 9.75       	 12.00   	 20   
 Interrupteur double allumage MUSIK 	 MUSIK INGELEC 	 APPAREILLAGE 	 17.50       	 20.00   	 10   
 Interrupteur va et vient MUSIK 	 MUSIK INGELEC 	 APPAREILLAGE 	 13.50       	 16.00   	 10   
 Interrupteur double va et vient MUSIK 	 MUSIK INGELEC 	 APPAREILLAGE 	 22.60       	 26.00   	 20   
 Poussoir rond lumineux MUSIK 	 MUSIK INGELEC 	 APPAREILLAGE 	 18.10       	 22.00   	 10   
 Prise de courant 2P MUSIK 	 MUSIK INGELEC 	 APPAREILLAGE 	 9.75       	 12.00   	 19   
 Sortie de fil MUSIK 	 MUSIK INGELEC 	 APPAREILLAGE 	 8.00       	 11.00   	 10   
 Poussoir Inversseur rideaux MUSIK 	 MUSIK INGELEC 	 APPAREILLAGE 	 26.00       	 29.00   	 2   
 Prise 8 broche Tél MUSIK 	 MUSIK INGELEC 	 APPAREILLAGE 	 24.00       	 27.00   	 6   
 Interrupteur simple allumage OPTIMO 	 OPTIMO LAP 	 APPAREILLAGE 	 10.00       	 12.00   	 16   
 Prise de courant 2P OPTIMO 	 OPTIMO LAP 	 APPAREILLAGE 	 10.00       	 12.00   	 15   
 Prise de courant 2P+T OPTIMO 	 OPTIMO LAP 	 APPAREILLAGE 	 11.00       	 14.00   	 11   
 Shut-off & flexible WC UNIROB 		 ROBINETTERIE 	 100.00       	 120.00   	 1   
 Robinet & Shut-off & flexible WC 		 ROBINETTERIE 	 120.00       	 140.00   	 1   
 Robinet double & shut-off WC 		 ROBINETTERIE 	 160.00       	 190.00   	 1   
 Machine collage PPR Cobra 		 OUTILLAGE 	 290.00       	 330.00   	 2   
 Brosse à chaux 		 OUTILLAGE 	 10.00       	 13.00   	 10   
 COUDE F 		 RETUBE 	11.00	15.00	 4   
 RACCORD F 		 RETUBE 	9.00	12.00	 28   
 RACCORD M 		 RETUBE 	9.00	12.00	 9   
 TEE F 		 RETUBE 	17.00	20.00	 16   
 COUDE APPLIQUE 		 RETUBE 	17.00	20.00	 10   
 COUDE EGAL 		 RETUBE 	12.00	15.00	 34   
 RACCORD EGAL 		 RETUBE 	12.00	15.00	 1   
 MANCHON MF HTM 		 LAITON 	6.50	10.00	 18   
 RACCORD MIXTE F 		 LAITON 	5.00	7.00	
 TEE 		 LAITON 	11.00	15.00	 16   
 COUDE MF 		 LAITON 	10.00	13.00	 16   
 COUDE FF CHROME 		 LAITON 	8.50	12.00	 11   
 COUDE FF LAITON 		 LAITON 	7.50	10.00	 38   
 MAMLON 		 LAITON 	5.00	8.00	 24   
 MANCHON  CHROME 		 LAITON 	4.00	7.00	 23   
 MANCHON  LAITON 		 LAITON 	7.00	10.00	 14   
 RALONGE MF 7CM 		 LAITON 	7.00	10.00	 7   
 REDUCTION FM 1/2 3/4 		 LAITON 	7.00	10.00	 29   
 MAMELON REDUIT 1/2 3/4 		 LAITON 	7.00	10.00	 12   
 BAGUE REDUIT 1/2 3/4 		 LAITON 	5.00	7.00	 39   
 RACCORD MITIG 3/4 		 LAITON 	5.50	10.00	 7   
 RACCORD MIXTE F 3/4 		 LAITON 	10.00	13.00	 6   
 MANCHON REDUIT MF 1/2 3/4 		 LAITON 	7.00	10.00	 8   
 MAMELON REDUIT 1/2 3/8 		 LAITON 	5.00	7.00	 25   
 MANCHON REDUIT MF 3/8 1/2  		 LAITON 	5.00	7.00	 24   
 REDUCTION MF 1/2 3/8 		 LAITON 	5.00	7.00	 44   
 BAGUE REDUIT 1/2 3/8 		 LAITON 	4.00	6.00	 14   
 RACCORD MIXTE M 3/8 		 LAITON 	5.00	7.00	 5   
 RACCORD MIXTE F 3/8 		 LAITON 	4.50	7.00	 116   
 DOUCHETTE COMPLET ORD 		 SANITAIRE 	30.00	40.00	 10   
 DOUCHETTE COMPLET OUPU 		 SANITAIRE 	40.00	50.00	 5   
 SIPHON GORGE 32 		 SANITAIRE 	11.00	17.00	 5   
 SIPHON 40 GRANDE BANDE ROMMY 		 SANITAIRE 	43.00	55.00	 6   
 SIPHON BAIGNOIRE & TREMP 		 SANITAIRE 	30.00	40.00	 3   
 SUPPORT PAPIER GENIQUE INOX 		 SANITAIRE 	38.00	50.00	 2   
 SUPPORT SERVIETTE INOX 		 SANITAIRE 	43.00	55.00	 2   
 LIQUIDE ANTICALCAIRE LAGARTO 		 SANITAIRE 	25.00	35.00	 8   
 TUYAU ENTREE MACHINE A LAVER 1.5M 		 SANITAIRE 	20.00	30.00	 6   
 TUYAU ENT MACHINE A LAVER 1.5M TANFLEKS 		 SANITAIRE 	25.00	35.00	 5   
 TUYAU ENT MACHINE A LAVER 2M TANFLEKS 		 SANITAIRE 	32.00	45.00	 5   
 MEMBRANE FAGOR 		 SANITAIRE 	2.00	7.00	 160   
 BEC FLEXIBLE DE MELANGEUR 		 SANITAIRE 	55.00	65.00	 1   
 RALANGE FLEXIBLE CHROME CUISINE 		 SANITAIRE 	50.00	65.00	 2   
 CHEVILLE 10 		 ELECTRICITE 	8.50	10.00	 29   
 MULTIPRISE 1.5M 2P+T 3POSTE ING 		 ELECTRICITE 	35.00	40.00	 6   
 MULTIPRISE 1.5M 2P+T 4POSTE ING 		 ELECTRICITE 	40.00	45.00	 6   
 MULTIPRISE 1.5M 2P+T 5POSTE ING 		 ELECTRICITE 	45.00	50.00	 6   
 BOITE ENCAS CARRE & VIS LAP 		 ELECTRICITE 	2.50	3.00	 115   
 GAINE ISOGRI 20 50M 		 ELECTRICITE 	67.00	75.00	 4   
 GAINE ISOGRI 25 50M 		 ELECTRICITE 	72.00	85.00	 3   
 GAINE ISOGRI 32 50M 		 ELECTRICITE 	105.00	115.00	 2   
 SERRURE ENCASTREE C55 		 QUINCAILLERIE 	29.00	35.00	 14   
 SERRURE ENCASTREE C56 		 QUINCAILLERIE 	38.00	50.00	 1   
 SERRURE ENCASTREE ALUMI 20MM 		 QUINCAILLERIE 	55.00	70.00	 8   
 SERRURE A BEC ALUMIN 20MM 		 QUINCAILLERIE 	65.00	75.00	 4   
 SERRURE A BILLE ALUMIN 25MM 		 QUINCAILLERIE 	68.00	80.00	 2   
 SERRURE A BILLE ALUMIN 25MM SC 		 QUINCAILLERIE 	40.00	50.00	 3   
 TUBE TRINGLE TORSADE 3M P*3 SP 		 QUINCAILLERIE 	25.00	30.00	 9   
 TUBE TRINGLE TORSADE 2.5M P*2.5 SP 		 QUINCAILLERIE 	62.50	75.00	 4   
 TUBE TRINGLE TORSADE 2.5M P*2.5 CH 		 QUINCAILLERIE 	100.00	112.50	 5.0   
 TUBE TRINGLE DORE 3M P*3 SP 		 QUINCAILLERIE 	45.00	54.00	 15   
 TUBE TRINGLE DORE 2.5M P*2.5 SP 		 QUINCAILLERIE 	37.50	45.00	 3.0   
 TUBE TRINGLE CHROME 3M P*3 SP 		 QUINCAILLERIE 	45.00	54.00	 7   
 EQUERRE NOIR 35 		 QUINCAILLERIE 	17.00	23.00	 10   
 FIXATION MITIGEUR 2B 		 QUINCAILLERIE 	6.00	9.00	 19   
 FIXATION MITIGEUR 1B 		 QUINCAILLERIE 	5.50	9.00	 14   
 CROCHET FIXATION CHAUFFE EAU ELEC 		 QUINCAILLERIE 	7.00	10.00	 3   
 FIXATION LAVABO MM 		 QUINCAILLERIE 	6.50	10.00	 12   
 FIXATION BIDET  		 QUINCAILLERIE 	7.00	10.00	 5   
 COLLIER SERRAGE 32-50  		 QUINCAILLERIE 	2.50	3.50	 18   
 COLLIER SERRAGE 25-40  		 QUINCAILLERIE 	2.20	3.00	 19   
 COLLIER SERRAGE 12-20 		 QUINCAILLERIE 	1.30	2.00	 90   
 COLLIER SERRAGE 10-16 		 QUINCAILLERIE 	1.10	2.00	 76   
 EQUERRE CHAISE 45MM 		 QUINCAILLERIE 	1.60	2.50	 106   
 SUPPORT FIXATION TABLEAU GM 		 QUINCAILLERIE 	1.20	2.00	 16   
 SUPPORT FIXATION TABLEAU MM 		 QUINCAILLERIE 	0.70	1.00	 3   
 SUPPORT FIXATION TABLEAU PM 		 QUINCAILLERIE 	0.45	0.80	 118   
 CROCHET 5*60 		 QUINCAILLERIE 	0.70	1.00	 244   
 CROCHET 5*40 		 QUINCAILLERIE 	0.60	1.00	 14   
 CROCHET 3*30 		 QUINCAILLERIE 	0.35	0.60	 59   
 BOUCHON FER 1/2 		 QUINCAILLERIE 	1.00	2.00	 56   
 ROULETTE NOIR 50 SANS FREIN 		 QUINCAILLERIE 	9.00	12.00	 10   
 ROULETTE NOIR 50 AVEC FREIN 		 QUINCAILLERIE 	11.00	14.00	 18   
 ROULETTE NOIR 75 SANS FREIN 		 QUINCAILLERIE 	18.00	22.00	 1   
 ROULETTE NOIR 75 AVEC FREIN 		 QUINCAILLERIE 	20.00	25.00	 6   
 SERRURE APPARENT AVEC TIR 14 		 QUINCAILLERIE 	70.00	85.00	 5   
 SERRURE APPARENT DOOR LOCK UNIMAX 		 QUINCAILLERIE 	55.00	65.00	 1   
 SERRURE APP AXE UNIMAX 		 QUINCAILLERIE 	80.00	95.00	 2   
 CADNA GUSUN SP 65 		 QUINCAILLERIE 	19.00	25.00	 3   
 CADNA GUSUN SP 66 		 QUINCAILLERIE 	23.00	35.00	 1   
 CADNA VACHETTE 		 QUINCAILLERIE 	14.00	18.00	 1   
 CADNA ORD 262 		 QUINCAILLERIE 	5.50	8.00	 1   
 CADNA ORD 263 		 QUINCAILLERIE 	6.50	9.00	 4   
 CADNA ORD 264 		 QUINCAILLERIE 	7.50	10.00	 3   
 CADNA ORD 265 		 QUINCAILLERIE 	10.00	13.00	 3   
 LAME SAUTEUSE BOSH 265 		 QUINCAILLERIE 	4.50	6.00	 53   
 DILUANT 3/4 		 DROGUERIE 	10.00	12.00	 18   
 JUPITER 3/4 		 DROGUERIE 	13.00	17.00	 7   
 JUPITER 1/4 		 DROGUERIE 	7.00	9.00	 1   
 CANON LINCER 5CLE 		 QUINCAILLERIE 	20.00	30.00	 2   
 CANON SP 5 CLE 		 QUINCAILLERIE 	38.00	50.00	 5    
"""

rows = []
lines = [line.strip() for line in raw_data.strip().split('\n') if line.strip()]

for index, line in enumerate(lines):
    # استخراج الأرقام الثلاثة الأخيرة (السعر التفضيلي، سعر البيع، الكمية)
    # نبحث عن الأرقام في نهاية السطر حتى لو كان هناك مسافات أو Tabs
    match = re.search(r'([\d\.\-]+)\s+([\d\.\-]+)\s+([\d\.\-]+)\s*$', line)
    
    if match:
        try:
            prix_promo = float(match.group(1))
            prix_vente = float(match.group(2))
            # إزالة أي سالب أو رموز غريبة من الكمية
            qte_str = match.group(3).replace('-', '')
            quantite = int(float(qte_str)) if qte_str else 0
            
            # ما تبقى من السطر قبل الأرقام هو (الاسم + الأسرة)
            text_part = line[:match.start()].strip()
            
            # نفصل الأسرة عن الاسم (الأسرة هي آخر كلمة أو كلمتين قبل الأرقام)
            # سنفترض أن الأسرة هي الجزء الأخير المفصول بـ Tab
            parts = re.split(r'\t+|\s{3,}', text_part)
            if len(parts) >= 2:
                famille = parts[-1].strip()
                designation = " ".join(parts[:-1]).strip()
            else:
                designation = text_part
                famille = "DIVERS"
                
            code_produit = f"P-{index+1:03d}"
            
            rows.append({
                "produit": code_produit,
                "designation": designation,
                "famille": famille,
                "prix_promo": prix_promo,
                "prix_vente": prix_vente,
                "quantite_tiers": quantite
            })
        except Exception as e:
            print(f"خطأ في السطر {index}: {e}")
    else:
         print(f"تخطي السطر {index} (لم يتم العثور على أرقام): {line[:50]}...")

df = pd.DataFrame(rows)
df.to_excel("produits_a_importer.xlsx", index=False)
print(f"\n✅ تم إنشاء الملف بنجاح! عدد المنتجات التي تمت معالجتها: {len(rows)}")