"""
TwoPackGAN (TensorFlow Edition)
===============================
Simple, readable GAN in Keras/TensorFlow 2.x for packet feature generation.
Outputs normalized vectors in [-1, 1] for downstream decoding.
"""

from __future__ import annotations
import numpy as np
import tensorflow as tf
from dataclasses import dataclass
from typing import Optional

@dataclass
class GANConfig:
    x_dim: int
    z_dim: int = 32
    hidden: int = 128
    lr: float = 1e-4
    epochs: int = 100
    batch_size: int = 64
    device: str = "auto"  # kept for symmetry; TF picks device automatically

class TwoPackGAN:
    def __init__(self, cfg: GANConfig):
        self.cfg = cfg
        self._build_models()

    def _build_models(self):
        x_dim, z_dim, h = self.cfg.x_dim, self.cfg.z_dim, self.cfg.hidden

        self.generator = tf.keras.Sequential(
            [
                tf.keras.layers.InputLayer(input_shape=(z_dim,)),
                tf.keras.layers.Dense(h, activation="relu"),
                tf.keras.layers.Dense(h * 2, activation="relu"),
                tf.keras.layers.Dense(x_dim, activation="tanh"),  # [-1, 1]
            ],
            name="Generator",
        )

        self.discriminator = tf.keras.Sequential(
            [
                tf.keras.layers.InputLayer(input_shape=(x_dim,)),
                tf.keras.layers.Dense(h * 2, activation="relu"),
                tf.keras.layers.Dense(h, activation="relu"),
                tf.keras.layers.Dense(1, activation="sigmoid"),
            ],
            name="Discriminator",
        )

        self.d_optimizer = tf.keras.optimizers.Adam(self.cfg.lr)
        self.g_optimizer = tf.keras.optimizers.Adam(self.cfg.lr)
        self.bce = tf.keras.losses.BinaryCrossentropy(from_logits=False)

    def _sample_z(self, n: int) -> np.ndarray:
        return np.random.normal(0, 1, (n, self.cfg.z_dim)).astype(np.float32)

    def train(self, X_train: np.ndarray, epochs: Optional[int] = None, batch_size: Optional[int] = None):
        if X_train.size == 0:
            print("[TwoPackGAN][TF] WARNING: train() received empty data.")
            return

        epochs = epochs or self.cfg.epochs
        batch_size = batch_size or self.cfg.batch_size
        n_batches = int(np.ceil(len(X_train) / batch_size))

        for epoch in range(epochs):
            np.random.shuffle(X_train)
            for i in range(n_batches):
                real = X_train[i*batch_size:(i+1)*batch_size]
                z = self._sample_z(len(real))

                # --- Train Discriminator ---
                with tf.GradientTape() as tape:
                    fake = self.generator(z, training=True)
                    d_real = self.discriminator(real, training=True)
                    d_fake = self.discriminator(fake, training=True)
                    d_loss = 0.5 * (
                        self.bce(tf.ones_like(d_real), d_real)
                        + self.bce(tf.zeros_like(d_fake), d_fake)
                    )
                grads = tape.gradient(d_loss, self.discriminator.trainable_variables)
                self.d_optimizer.apply_gradients(zip(grads, self.discriminator.trainable_variables))

                # --- Train Generator ---
                with tf.GradientTape() as tape:
                    z2 = self._sample_z(len(real))
                    gen = self.generator(z2, training=True)
                    d_gen = self.discriminator(gen, training=True)
                    g_loss = self.bce(tf.ones_like(d_gen), d_gen)
                grads = tape.gradient(g_loss, self.generator.trainable_variables)
                self.g_optimizer.apply_gradients(zip(grads, self.generator.trainable_variables))

            if (epoch + 1) % max(1, epochs // 10) == 0:
                print(f"[TwoPackGAN][TF] epoch {epoch+1}/{epochs} | D={float(d_loss):.4f} | G={float(g_loss):.4f}")

    def sample(self, n: int) -> np.ndarray:
        z = self._sample_z(n)
        x_hat = self.generator.predict(z, verbose=0)
        return np.clip(x_hat, -1, 1).astype(np.float32)
