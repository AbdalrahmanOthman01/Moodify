"""
Custom CNN Architecture for Facial Emotion Recognition.
Trained from scratch (Phase 4).
Input: 48x48 Grayscale image (1 channel).
Output: 6 Emotion classes (angry, fear, happy, neutral, sad, surprise).
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


class EmotionCNN(nn.Module):
    """
    Custom 4-block Convolutional Neural Network for 48x48 Grayscale Facial Emotion Recognition.
    Matches exact architecture used in training (Phase 4).
    """

    def __init__(self, num_classes=6):
        super().__init__()

        # ====================================================
        # BLOCK 1
        # ====================================================
        self.conv1 = nn.Conv2d(1, 64, kernel_size=3, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(64)
        self.conv2 = nn.Conv2d(64, 64, kernel_size=3, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(64)
        self.pool1 = nn.MaxPool2d(2)
        self.dropout1 = nn.Dropout2d(0.10)

        # ====================================================
        # BLOCK 2
        # ====================================================
        self.conv3 = nn.Conv2d(64, 128, kernel_size=3, padding=1, bias=False)
        self.bn3 = nn.BatchNorm2d(128)
        self.conv4 = nn.Conv2d(128, 128, kernel_size=3, padding=1, bias=False)
        self.bn4 = nn.BatchNorm2d(128)
        self.pool2 = nn.MaxPool2d(2)
        self.dropout2 = nn.Dropout2d(0.15)

        # ====================================================
        # BLOCK 3
        # ====================================================
        self.conv5 = nn.Conv2d(128, 256, kernel_size=3, padding=1, bias=False)
        self.bn5 = nn.BatchNorm2d(256)
        self.conv6 = nn.Conv2d(256, 256, kernel_size=3, padding=1, bias=False)
        self.bn6 = nn.BatchNorm2d(256)
        self.pool3 = nn.MaxPool2d(2)
        self.dropout3 = nn.Dropout2d(0.20)

        # ====================================================
        # BLOCK 4
        # ====================================================
        self.conv7 = nn.Conv2d(256, 512, kernel_size=3, padding=1, bias=False)
        self.bn7 = nn.BatchNorm2d(512)
        self.conv8 = nn.Conv2d(512, 512, kernel_size=3, padding=1, bias=False)
        self.bn8 = nn.BatchNorm2d(512)
        self.global_pool = nn.AdaptiveAvgPool2d((1, 1))

        # ====================================================
        # CLASSIFIER
        # ====================================================
        self.fc1 = nn.Linear(512, 256)
        self.fc_bn = nn.BatchNorm1d(256)
        self.fc_dropout = nn.Dropout(0.40)
        self.fc2 = nn.Linear(256, num_classes)

    def forward(self, x):
        # Feature Block 1
        x = F.relu(self.bn1(self.conv1(x)))
        x = F.relu(self.bn2(self.conv2(x)))
        x = self.dropout1(self.pool1(x))

        # Feature Block 2
        x = F.relu(self.bn3(self.conv3(x)))
        x = F.relu(self.bn4(self.conv4(x)))
        x = self.dropout2(self.pool2(x))

        # Feature Block 3
        x = F.relu(self.bn5(self.conv5(x)))
        x = F.relu(self.bn6(self.conv6(x)))
        x = self.dropout3(self.pool3(x))

        # Feature Block 4
        x = F.relu(self.bn7(self.conv7(x)))
        x = F.relu(self.bn8(self.conv8(x)))
        x = self.global_pool(x)

        # Flatten & Classifier
        x = torch.flatten(x, 1)
        x = F.relu(self.fc_bn(self.fc1(x)))
        x = self.fc_dropout(x)
        x = self.fc2(x)

        return x
