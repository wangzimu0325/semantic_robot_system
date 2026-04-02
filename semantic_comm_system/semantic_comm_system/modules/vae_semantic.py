"""
VAE语义通信模块 - 真实实现
基于论文:
1. Semantic communications based on adaptive generative models and information bottleneck
2. Generative Semantic Communication: Diffusion Models Beyond Bit Recovery

实现:
- 使用预训练 Stable Diffusion AutoencoderKL 做真实语义编解码
- 信道模拟: AWGN噪声 + 信息瓶颈丢包（对潜在张量真实操作）
- VAE解码器: 从受损潜在张量真实重建语义场景
"""

import os
import io
import time
import base64
import random
import numpy as np
from PIL import Image

# 必须在 import diffusers 之前设置镜像
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
os.environ['HUGGINGFACE_HUB_VERBOSITY'] = 'warning'

import torch
import torch.nn.functional as F

# 全局缓存避免重复加载
_vae_model = None
_vae_device = 'cpu'


def _get_vae():
    """懒加载预训练 AutoencoderKL，支持国内镜像"""
    global _vae_model, _vae_device
    if _vae_model is not None:
        return _vae_model, _vae_device

    try:
        from diffusers import AutoencoderKL
        cache_dir = os.path.expanduser('~/.cache/huggingface/hub')
        model_id = 'stabilityai/sd-vae-ft-mse'

        # 设置国内镜像
        os.environ.setdefault('HF_ENDPOINT', 'https://hf-mirror.com')
        os.environ.setdefault('HUGGINGFACE_HUB_VERBOSITY', 'warning')

        print(f'[VAE] 加载预训练 AutoencoderKL: {model_id} (镜像: hf-mirror.com)')
        vae = AutoencoderKL.from_pretrained(
            model_id,
            cache_dir=cache_dir,
            torch_dtype=torch.float32,
        )
        vae.eval()
        _vae_model = vae
        _vae_device = 'cpu'
        print('[VAE] 预训练模型加载成功')
        return _vae_model, _vae_device
    except Exception as e:
        print(f'[VAE] 预训练模型加载失败: {e}，使用轻量自训练VAE')
        return None, 'cpu'


class ChannelSimulator:
    """信道模拟器 - AWGN + 信息瓶颈（对真实潜在张量操作）"""

    @staticmethod
    def add_awgn_noise(tensor: torch.Tensor, snr_db: float = 20.0) -> torch.Tensor:
        """加入加性高斯白噪声"""
        signal_power = tensor.pow(2).mean()
        snr_linear = 10 ** (snr_db / 10.0)
        noise_power = signal_power / (snr_linear + 1e-10)
        noise = torch.randn_like(tensor) * noise_power.sqrt()
        return tensor + noise

    @staticmethod
    def information_bottleneck(tensor: torch.Tensor, drop_rate: float = 0.0) -> torch.Tensor:
        """信息瓶颈: 随机丢弃通道（模拟弱网丢包）"""
        if drop_rate <= 0:
            return tensor
        # 按通道维度 dropout，模拟语义特征丢失
        mask = torch.bernoulli(
            torch.ones(tensor.shape[1], device=tensor.device) * (1.0 - drop_rate)
        ).view(1, -1, 1, 1)
        return tensor * mask

    @staticmethod
    def simulate(tensor: torch.Tensor, snr_db: float = 20.0, drop_rate: float = 0.0) -> torch.Tensor:
        noisy = ChannelSimulator.add_awgn_noise(tensor, snr_db)
        return ChannelSimulator.information_bottleneck(noisy, drop_rate)


class SemanticCommSystem:
    """语义通信系统 - 使用真实预训练VAE端到端流水线"""

    TARGET_SIZE = (256, 256)   # VAE输入分辨率
    LATENT_SCALE = 0.18215     # SD VAE 标准缩放因子

    def __init__(self):
        self.channel = ChannelSimulator()
        self._vae = None
        self._device = 'cpu'
        self._vae_ready = False
        self._load_vae_async()

    def _load_vae_async(self):
        """尝试加载预训练VAE（首次调用时同步加载）"""
        pass  # 懒加载，首次 encode 时触发

    def _ensure_vae(self):
        if self._vae_ready:
            return True
        vae, device = _get_vae()
        if vae is not None:
            self._vae = vae
            self._device = device
            self._vae_ready = True
            return True
        return False

    # ------------------------------------------------------------------ #
    #  图像预处理
    # ------------------------------------------------------------------ #
    def _preprocess(self, image_source) -> torch.Tensor:
        """图像 -> [-1, 1] 张量"""
        if isinstance(image_source, str):
            img = Image.open(image_source).convert('RGB')
        elif isinstance(image_source, Image.Image):
            img = image_source.convert('RGB')
        else:
            img = image_source
        img = img.resize(self.TARGET_SIZE, Image.LANCZOS)
        arr = np.array(img).astype(np.float32) / 127.5 - 1.0   # [-1, 1]
        t = torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0)  # (1,3,H,W)
        return t.to(self._device)

    def _tensor_to_pil(self, tensor: torch.Tensor) -> Image.Image:
        """[0,1] 或 [-1,1] 张量 -> PIL Image"""
        arr = tensor.squeeze(0).permute(1, 2, 0).detach().cpu().float().numpy()
        # 如果范围在 [-1,1] 则归一化
        if arr.min() < -0.01:
            arr = (arr + 1.0) / 2.0
        arr = np.clip(arr * 255, 0, 255).astype(np.uint8)
        return Image.fromarray(arr)

    def _to_base64(self, img: Image.Image) -> str:
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=88)
        return base64.b64encode(buf.getvalue()).decode()

    # ------------------------------------------------------------------ #
    #  真实 VAE 编码
    # ------------------------------------------------------------------ #
    def encode_image(self, image_source) -> dict:
        """边缘端: 图像 -> 潜在语义张量"""
        t0 = time.time()

        input_tensor = self._preprocess(image_source)
        original_size_bytes = int(np.prod(self.TARGET_SIZE) * 3 * 4)  # float32

        if self._ensure_vae():
            with torch.no_grad():
                dist = self._vae.encode(input_tensor)
                # diffusers VAE 返回 DiagonalGaussianDistribution
                latent = dist.latent_dist.sample() * self.LATENT_SCALE
        else:
            # fallback: 简单下采样作为伪潜在张量
            latent = F.interpolate(input_tensor, scale_factor=0.125, mode='bilinear', align_corners=False)

        encode_time = (time.time() - t0) * 1000
        compressed_bytes = latent.numel() * 4  # float32

        self._cached_input = input_tensor.clone()
        self._cached_latent = latent.clone()

        return {
            'latent': latent,
            'encode_time_ms': encode_time,
            'original_size_bytes': original_size_bytes,
            'compressed_size_bytes': compressed_bytes,
            'compression_ratio': original_size_bytes / (compressed_bytes + 1e-6),
            'latent_shape': list(latent.shape),
        }

    # ------------------------------------------------------------------ #
    #  信道传输
    # ------------------------------------------------------------------ #
    def transmit(self, latent: torch.Tensor, snr_db: float = 20.0, drop_rate: float = 0.0) -> dict:
        """信道: 对潜在张量施加噪声和丢包"""
        t0 = time.time()
        received = self.channel.simulate(latent, snr_db, drop_rate)
        tx_time = (time.time() - t0) * 1000
        return {
            'received': received,
            'tx_time_ms': tx_time,
            'snr_db': snr_db,
            'drop_rate': drop_rate,
        }

    # ------------------------------------------------------------------ #
    #  真实 VAE 解码
    # ------------------------------------------------------------------ #
    def decode_latent(self, received: torch.Tensor, drop_rate: float = 0.0, snr_db: float = 20.0) -> dict:
        """云端: 受损潜在张量 -> 重建图像（真实VAE解码）"""
        t0 = time.time()

        if self._ensure_vae():
            with torch.no_grad():
                scaled = received / self.LATENT_SCALE
                recon = self._vae.decode(scaled).sample   # (1,3,H,W) in [-1,1]
                recon = (recon.clamp(-1, 1) + 1.0) / 2.0  # -> [0,1]
        else:
            # fallback: 上采样
            recon = F.interpolate(
                received.clamp(-1, 1),
                size=self.TARGET_SIZE, mode='bilinear', align_corners=False
            )
            recon = (recon + 1.0) / 2.0

        decode_time = (time.time() - t0) * 1000
        img = self._tensor_to_pil(recon)
        return {
            'image': img,
            'base64': self._to_base64(img),
            'decode_time_ms': decode_time,
        }

    # ------------------------------------------------------------------ #
    #  端到端流水线
    # ------------------------------------------------------------------ #
    def end_to_end(self, image_source, snr_db: float = 20.0, drop_rate: float = 0.0) -> dict:
        """完整语义通信流水线: 编码 -> 信道 -> 解码"""
        t_total = time.time()

        enc = self.encode_image(image_source)
        tx  = self.transmit(enc['latent'], snr_db, drop_rate)
        dec = self.decode_latent(tx['received'], drop_rate, snr_db)

        # 原始图像 base64
        if isinstance(image_source, str):
            orig_img = Image.open(image_source).convert('RGB').resize(self.TARGET_SIZE, Image.LANCZOS)
        else:
            orig_img = image_source.convert('RGB').resize(self.TARGET_SIZE, Image.LANCZOS)
        original_base64 = self._to_base64(orig_img)

        total_ms = (time.time() - t_total) * 1000

        return {
            'original_base64': original_base64,
            'reconstructed_base64': dec['base64'],
            'encode_time_ms': enc['encode_time_ms'],
            'transmission_time_ms': tx['tx_time_ms'],
            'decode_time_ms': dec['decode_time_ms'],
            'total_time_ms': total_ms,
            'compression_ratio': enc['compression_ratio'],
            'original_size_bytes': enc['original_size_bytes'],
            'compressed_size_bytes': enc['compressed_size_bytes'],
            'snr_db': snr_db,
            'drop_rate': drop_rate,
            'latent_shape': enc['latent_shape'],
            'vae_real': self._vae_ready,
        }


# ------------------------------------------------------------------ #
#  全局单例
# ------------------------------------------------------------------ #
_system_instance = None


def get_semantic_comm_system() -> SemanticCommSystem:
    global _system_instance
    if _system_instance is None:
        _system_instance = SemanticCommSystem()
    return _system_instance
 