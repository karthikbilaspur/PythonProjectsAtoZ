import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from tqdm import tqdm
import math

@torch.no_grad()
def quantize_tensor(x, num_bits=4, group_size=128, sym=True):
    """
    Quantize tensor to 4-bit with per-group scales.
    Returns quantized tensor + scales + zeros
    """
    assert num_bits == 4, "This example is for 4-bit"
    maxq = 2 ** num_bits - 1

    x_shape = x.shape
    x = x.reshape(-1, group_size)

    if sym:
        # Symmetric quantization: [-8, 7]
        scale = x.abs().max(dim=-1, keepdim=True)[0] / 8
        scale = torch.clamp(scale, min=1e-5)
        q_x = torch.round(x / scale).clamp(-8, 7)
        zero = torch.zeros_like(scale)
    else:
        # Asymmetric quantization: [0, 15]
        min_val = x.amin(dim=-1, keepdim=True)
        max_val = x.amax(dim=-1, keepdim=True)
        scale = (max_val - min_val) / maxq
        scale = torch.clamp(scale, min=1e-5)
        zero = torch.round(-min_val / scale)
        q_x = torch.round(x / scale + zero).clamp(0, maxq)

    q_x = q_x.reshape(x_shape)
    scale = scale.reshape(x_shape[0], -1)
    zero = zero.reshape(x_shape[0], -1)
    return q_x.to(torch.int8), scale, zero

@torch.no_grad()
def dequantize_tensor(q_x, scale, zero, group_size=128):
    """Dequantize back to fp16 for inference"""
    q_x = q_x.reshape(-1, group_size)
    scale = scale.repeat_interleave(group_size, dim=1)
    zero = zero.repeat_interleave(group_size, dim=1)
    fp_x = (q_x - zero) * scale
    return fp_x.reshape(q_x.shape[0], -1)

class GPTQ:
    def __init__(self, layer):
        self.layer = layer
        self.dev = layer.weight.device
        W = layer.weight.data.clone()
        self.rows, self.columns = W.shape

        self.H = torch.zeros((self.columns, self**250_quantization_gptq.py**
GPTQ 4-bit quantization from scratch in PyTorch. This is the core idea behind `AutoGPTQ` and `GPTQ-for-LLaMa`.

GPTQ = Gradient-based Post-Training Quantization. It quantizes weights layer by layer, using the Hessian/inverse of activations to minimize quantization error.

### **The Core Algorithm**

For each layer, GPTQ does:
1. Compute Hessian `H = 2 * X^T @ X` where X is layer inputs from calibration data
2. For each column `i` in weight matrix:
   - Quantize column `i` to 4-bit
   - Compute quantization error `err = W[:,i] - Q[:,i]`
   - Update remaining columns `W[:, i+1:]` to compensate: `W[:, i+1:] -= err * H[i, i+1:] / H[i,i]`

Here's a minimal implementation you can run:

```python
import torch
import torch.nn as nn
from tqdm import tqdm

@torch.no_grad()
def quantize_to_4bit(w):
    """
    Symmetric 4-bit quantization: int4 range = [-8, 7]
    """
    max_val = w.abs().max(dim=-1, keepdim=True)[0]
    scale = max_val / 7.0 # 7 = max int4
    scale[scale == 0] = 1.0
    q = torch.clamp(torch.round(w / scale), -8, 7)
    return q * scale, scale, q.to(torch.int8)

@torch.no_grad()
def gptq_quantize_layer(layer: nn.Linear, cal_data: torch.Tensor, block_size: int = 128):
    """
    GPTQ quantization for a single nn.Linear layer

    Args:
        layer: nn.Linear to quantize
        cal_data: [num_samples, in_features] calibration inputs to this layer
        block_size: process weights in blocks to reduce memory of H^-1
    """
    W = layer.weight.data.clone().float() # [out_features, in_features]
    H = cal_data.T @ cal_data # [in_features, in_features] Hessian
    dead = torch.diag(H) == 0
    H[dead, dead] = 1 # avoid division by zero for unused channels

    # Dampening for numerical stability
    damp = 0.01 * torch.mean(torch.diag(H))
    H += torch.eye(H.shape[0], device=H.device) * damp

    # Cholesky inverse: faster + more stable than torch.inverse
    H = torch.cholesky_inverse(torch.linalg.cholesky(H))
    H = torch.linalg.cholesky(H, upper=True)

    Q = torch.zeros_like(W)
    Scales = torch.zeros(W.shape[0], (W.shape[1] + block_size - 1) // block_size, device=W.device)

    for i1 in range(0, W.shape[1], block_size):
        i2 = min(i1 + block_size, W.shape[1])
        count = i2 - i1

        W_block = W[:, i1:i2].clone() # [out, block]
        Q_block = torch.zeros_like(W_block)
        H_block = H[i1:i2, i1:i2] # [block, block]

        # Quantize one column at a time
        for i in range(count):
            col = i1 + i
            w = W_block[:, i] # [out_features]

            # 1. Quantize this column
            q, scale, _ = quantize_to_4bit(w.unsqueeze(1))
            Q_block[:, i] = q.squeeze(1)
            Scales[:, i1 // block_size] = scale.squeeze(1)

            # 2. Compute error
            err = (w - Q_block[:, i]) / H_block[i, i] # [out_features]

            # 3. Update weights in block to compensate
            W_block[:, i:] -= err.unsqueeze(1) @ H_block[i, i:].unsqueeze(0)

        Q[:, i1:i2] = Q_block
        # 4. Update remaining weights using error propagation
        if i2 < W.shape[1]:
            W[:, i2:] -= err.unsqueeze(1) @ H[i1:i2, i2:]

    layer.weight.data = Q.to(layer.weight.dtype)
    return layer, Scales

@torch.no_grad()
def gptq_model(model, cal_dataloader, dev='cuda'):
    """
    Run GPTQ on all linear layers in model
    cal_dataloader: yields input batches, shape [batch, seq, hidden]
    """
    model.eval()
    layers = get_layers(model) # you need to implement: return dict of {name: layer}

    for name in tqdm(layers):
        layer = layers[name]
        if not isinstance(layer, nn.Linear):
            continue

        # 1. Hook to collect inputs to this layer
        cache = {'data': []}
        def hook(m, inp, _):
            x = inp[0].detach().cpu()
            cache['data'].append(x)

        handle = layer.register_forward_hook(hook)

        # 2. Run calibration data through model up to this layer
        for batch in cal_dataloader:
            batch = batch.to(dev)
            model(batch)
        handle.remove()

        # 3. Quantize
        cal_data = torch.cat(cache['data'], dim=0).flatten(0, 1).to(dev) # [num_tokens, in_features]
        layer, scales = gptq_quantize_layer(layer.to(dev), cal_data)
        layers[name] = layer.cpu()

        # 4. Delete cache to save memory
        torch.cuda.empty_cache()

    return model

def get_layers(model):
    """
    Example for LLaMA: return all nn.Linear in attention + MLP
    Modify for your architecture
    """
    layers = {}
    for name, module in model.named_modules():
        if isinstance(module, nn.Linear) and 'lm_head' not in name:
            layers[name] = module
    return layers

# Example usage
if __name__ == "__main__":
    model = YourModel().cuda()
    calib_loader = get_calibration_data() # List of tensors [batch, seq_len]

    model_quant = gptq_model(model, calib_loader)
    torch.save(model_quant.state_dict(), "model_gptq_4bit.pth")