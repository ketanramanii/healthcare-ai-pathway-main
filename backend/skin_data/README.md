Please place your skin image dataset here to train the MobileNetV2 model.

Expected structure:

backend/skin_data/
  train/
    melanoma/
    nevus/
    basal_cell/
    actinic_keratosis/
    benign_keratosis/
    dermatofibroma/
    vascular_lesion/
  val/
    melanoma/
    nevus/
    basal_cell/
    actinic_keratosis/
    benign_keratosis/
    dermatofibroma/
    vascular_lesion/

Guidelines:
- Put JPEG/PNG images in each class folder.
- Aim for at least 50–100 images per class for reasonable training; more is better.
- Validation (`val`) should contain representative images not used in training.

Once dataset is placed, run:

```powershell
C:/Users/ketan/Downloads/healthcare-ai-pathway-main/.venv/Scripts/python.exe backend/train_skin_model.py
```

This will produce `backend/models/skin_model.h5` and `backend/models/skin_classes.json`.
