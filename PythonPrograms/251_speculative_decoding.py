import torch
import torch.nn.functional as F
from typing import Tuple, List

def top_k_top_p_sampling(logits: torch.Tensor, top_k: int = 0, top_p: float = 1.0, temperature: float = 1.0) -> torch.Tensor:
    """
    Sample from logits with temperature, top-k and nucleus top-p filtering.
    """
    logits = logits / max(temperature, 1e-5)

    # Top-k filtering
    if top_k > 0:
        top_k = min(top_k, logits.size(-1))
        indices_to_remove = logits < torch.topk(logits, top_k)[0][..., -1, None]
        logits[indices_to_remove] = -float('inf')

    # Top-p filtering
    if top_p < 1.0:
        sorted_logits, sorted_indices = torch.sort(logits, descending=True)
        cumulative_probs = torch.cumsum(F.softmax(sorted_logits, dim=-1), dim=-1)
        sorted_indices_to_remove = cumulative_probs > top_p
        sorted_indices_to_remove[..., 1:] = sorted_indices_to_remove[..., :-1].clone()
        sorted_indices_to_remove[..., 0] = 0
        indices_to_remove = sorted_indices_to_remove.scatter(1, sorted_indices, sorted_indices_to_remove)
        logits[indices_to_remove] = -float('inf')

    probs = F.softmax(logits, dim=-1)
    return torch.multinomial(probs, num_samples=1)

@torch.no_grad()
def speculative_decode(
    target_model,
    draft_model,
    tokenizer,
    prompt: str,
    max_new_tokens: int = 128,
    gamma: int = 4,
    temperature: float = 1.0,
    top_k: int = 0,
    top_p: float = 1.0,
    device: str = "cuda" if torch.cuda.is_available() else "cpu"
) -> str:
    """
    Speculative decoding algorithm.

    Args:
        target_model: Large, accurate model we want output from
        draft_model: Small, fast model that proposes tokens
        tokenizer: Tokenizer shared by both models
        prompt: Input text
        max_new_tokens: Max tokens to generate
        gamma: Number of tokens the draft model speculates ahead
        temperature, top_k, top_p: Sampling params

    Returns:
        Generated text
    """
    target_model.eval()
    draft_model.eval()

    input_ids = tokenizer.encode(prompt, return_tensors="pt").to(device)
    generated_len = 0

    while generated_len < max_new_tokens:
        # 1. Draft model speculates gamma tokens
        draft_tokens = []
        draft_probs = []
        x = input_ids

        for _ in range(gamma):
            logits = draft_model(x).logits[:, -1, :]
            token = top_k_top_p_sampling(logits, top_k, top_p, temperature)
            prob = F.softmax(logits / temperature, dim=-1).gather(-1, token)

            draft_tokens.append(token)
            draft_probs.append(prob)
            x = torch.cat([x, token], dim=-1)

            if token.item() == tokenizer.eos_token_id:
                break

        if not draft_tokens:
            break

        draft_tokens = torch.cat(draft_tokens, dim=-1) # [1, gamma]

        # 2. Target model verifies all draft tokens in parallel
        target_logits = target_model(torch.cat([input_ids, draft_tokens], dim=-1)).logits
        # Get logits for positions corresponding to draft tokens
        target_logits = target_logits[:, input_ids.shape[1]-1:-1, :] # [1, gamma, vocab]
        target_probs = F.softmax(target_logits / temperature, dim=-1)

        # 3. Accept/reject loop
        n = draft_tokens.shape[1]
        accepted_len = 0

        for i in range(n):
            draft_prob = draft_probs[i]
            target_prob = target_probs[:, i, draft_tokens[:, i]]

            # Accept with probability min(1, target/draft)
            if torch.rand(1, device=device) < torch.minimum(
                torch.ones_like(target_prob), target_prob / draft_prob
            ):
                accepted_len += 1
            else:
                # Reject: sample from adjusted distribution and stop
                logits = target_logits[:, i, :]
                draft_dist = F.softmax(draft_model(torch.cat([input_ids, draft_tokens[:, :i]], dim=-1)).logits[:, -1, :] / temperature, dim=-1)
                target_dist = F.softmax(logits / temperature, dim=-1)
                adj_dist = torch.clamp(target_dist - draft_dist, min=0)
                adj_dist = adj_dist / adj_dist.sum(dim=-1, keepdim=True)
                next_token = torch.multinomial(adj_dist, num_samples=1)
                input_ids = torch.cat([input_ids, draft_tokens[:, :i], next_token], dim=-1)
                break
        else:
            # All draft tokens accepted, sample one more from target
            next_token = top_k_top_p_sampling(target_logits[:, -1, :], top_k, top_p, temperature)
            input_ids = torch.cat([input_ids, draft_tokens, next_token], dim=-1)
            accepted_len += 1

        if accepted_len < n:
            generated_len += accepted_len + 1
        else:
            input_ids = torch.cat([input_ids, draft_tokens], dim=-1)
            generated_len += accepted_len

        if input_ids[0, -1].item() == tokenizer.eos_token_id:
            break

    return tokenizer.decode(input_ids[0], skip_special_tokens=True)

# Example usage
if __name__ == "__main__":
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = "cuda" if torch.cuda.is_available() else "cpu"

    # Load models: small draft + large target. Must use same tokenizer
    model_name = "meta-llama/Llama-2-7b-hf"
    draft_name = "meta-llama/Llama-2-7b-hf" # In practice use a tiny model like TinyLlama

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    target_model = AutoModelForCausalLM.from_pretrained(model_name, torch_dtype=torch.float16).to(device)
    draft_model = AutoModelForCausalLM.from_pretrained(draft_name, torch_dtype=torch.float16).to(device)

    prompt = "The future of AI is"
    output = speculative_decode(
        target_model, draft_model, tokenizer, prompt,
        max_new_tokens=50, gamma=4, temperature=0.8, top_p=0.95
    )
    print(output)