"""Fit feature representations using development training rows only."""

import torch
from sklearn.decomposition import PCA
from torch import nn
from torch.nn import functional as F

REDUCTIONS = ("none", "pca", "ae", "vae", "dae", "sae")
BATCH_SIZE = 1024
LEARNING_RATE = 0.001


class Autoencoder(nn.Module):
    def __init__(self, features, latent, method):
        super().__init__()
        self.method = method
        encoder_size = latent * 2 if method == "vae" else latent
        self.encoder = nn.Sequential(
            nn.Linear(features, 64), nn.ReLU(), nn.Linear(64, encoder_size)
        )
        self.decoder = nn.Sequential(nn.Linear(latent, 64), nn.ReLU(), nn.Linear(64, features))

    def loss(self, clean):
        inputs = clean + 0.2 * torch.randn_like(clean) if self.method == "dae" else clean
        encoded = self.encoder(inputs)
        penalty = 0
        if self.method == "vae":
            mean, log_variance = encoded.chunk(2, dim=1)
            log_variance = log_variance.clamp(-10, 10)
            encoded = mean + torch.exp(0.5 * log_variance) * torch.randn_like(mean)
            penalty = 0.01 * 0.5 * (mean.square() + log_variance.exp() - 1 - log_variance).mean()
        elif self.method == "sae":
            penalty = 0.01 * encoded.abs().mean()
        return F.mse_loss(self.decoder(encoded), clean) + penalty

    def encode(self, inputs):
        encoded = self.encoder(inputs)
        # The VAE uses its posterior mean as a deterministic feature vector.
        return encoded.chunk(2, dim=1)[0] if self.method == "vae" else encoded


def train_batches(model, tensors, loss, epochs, batch_size=BATCH_SIZE):
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)
    for _ in range(epochs):
        order = torch.randperm(len(tensors[0]), device=tensors[0].device)
        for indices in order.split(batch_size):
            optimizer.zero_grad()
            value = loss(*(tensor[indices] for tensor in tensors))
            value.backward()
            optimizer.step()
    model.eval()


def represent(train, validation, method, latent, epochs, seed, device):
    if method == "none":
        return train, validation
    if method == "pca":
        pca = PCA(n_components=latent, svd_solver="full").fit(train)
        return pca.transform(train), pca.transform(validation)

    torch.manual_seed(seed)
    model = Autoencoder(train.shape[1], latent, method).to(device)
    inputs = torch.as_tensor(train, device=device)
    train_batches(model, (inputs,), model.loss, epochs)
    with torch.inference_mode():
        return tuple(
            model.encode(torch.as_tensor(values, device=device)).cpu().numpy()
            for values in (train, validation)
        )
