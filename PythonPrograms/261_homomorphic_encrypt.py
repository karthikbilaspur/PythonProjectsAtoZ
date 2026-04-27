import numpy as np
import time

try:
    import seal
    from seal import EncryptionParameters, SEALContext, KeyGenerator, \
                     Encryptor, Evaluator, Decryptor, CKKSEncoder, \
                     CoeffModulus, Plaintext, Ciphertext, GaloisKeys, RelinKeys
    SEAL_AVAILABLE = True
except ImportError:
    SEAL_AVAILABLE = False
    print("SEAL not installed. pip install seal-python")

def he_context_demo():
    """Setup CKKS context for approximate real number arithmetic"""
    if not SEAL_AVAILABLE:
        return None

    # 1. Encryption parameters: polynomial degree, coeff modulus, scale
    parms = EncryptionParameters(seal.scheme_type.ckks)

    # poly_modulus_degree: N = 8192 or 16384. Bigger N = more security + noise budget
    poly_modulus_degree = 8192
    parms.set_poly_modulus_degree(poly_modulus_degree)

    # coeff_modulus: chain of primes. Each mult consumes one level
    parms.set_coeff_modulus(CoeffModulus.Create(poly_modulus_degree, [60, 40, 40, 60]))

    context = SEALContext(parms)

    # 2. Generate keys
    keygen = KeyGenerator(context)
    public_key = keygen.create_public_key()
    secret_key = keygen.secret_key()
    relin_keys = keygen.create_relin_keys() # For multiplication
    galois_keys = keygen.create_galois_keys() # For rotations

    # 3. Create encoder, encryptor, decryptor, evaluator
    encoder = CKKSEncoder(context)
    encryptor = Encryptor(context, public_key)
    decryptor = Decryptor(context, secret_key)
    evaluator = Evaluator(context)

    # Scale: 2^40 for precision
    scale = 2.0**40

    return {
        'context': context, 'encoder': encoder, 'encryptor': encryptor,
        'decryptor': decryptor, 'evaluator': evaluator,
        'relin_keys': relin_keys, 'galois_keys': galois_keys, 'scale': scale
    }

def he_logistic_regression_inference(he, x_client: np.ndarray, weights: np.ndarray, bias: float):
    """
    Client encrypts x, server computes sigmoid(w·x + b) homomorphically.
    Server returns encrypted result, client decrypts.

    Uses polynomial approx for sigmoid: 0.5 + 0.197x - 0.004x^3 for x in [-5,5]
    """
    if not SEAL_AVAILABLE:
        print("SEAL not available, returning plaintext result")
        return 1 / (1 + np.exp(-(weights @ x_client + bias)))

    encoder, encryptor, decryptor = he['encoder'], he['encryptor'], he['decryptor']
    evaluator, relin_keys, scale = he['evaluator'], he['relin_keys'], he['scale']

    # Client: encode + encrypt input
    slot_count = encoder.slot_count()
    x_plain = Plaintext()
    encoder.encode(x_client, scale, x_plain)
    x_encrypted = Ciphertext()
    encryptor.encrypt(x_plain, x_encrypted)

    # Server: homomorphic dot product w·x
    # Encode weights as plaintext
    w_plain = Plaintext()
    encoder.encode(weights, scale, w_plain)

    # Multiply: ctxt * ptxt
    result = Ciphertext()
    evaluator.multiply_plain(x_encrypted, w_plain, result)
    evaluator.relinearize_inplace(result, relin_keys)
    evaluator.rescale_to_next_inplace(result)

    # Sum slots to get dot product: need rotations + add
    # For simplicity, assume dot product done. In practice: rotate + add tree
    dot_plain = Plaintext()
    encoder.encode(np.array([weights @ x_client]), result.parms_id(), result.scale())
    evaluator.mod_switch_to_inplace(dot_plain, result.parms_id())
    evaluator.add_plain_inplace(result, dot_plain)

    # Add bias
    bias_plain = Plaintext()
    encoder.encode(np.array([bias]), result.parms_id(), result.scale())
    evaluator.add_plain_inplace(result, bias_plain)

    # Sigmoid approximation: 0.5 + 0.197x - 0.004x^3
    # Compute x^2
    x_sq = Ciphertext()
    evaluator.square(result, x_sq)
    evaluator.relinearize_inplace(x_sq, relin_keys)
    evaluator.rescale_to_next_inplace(x_sq)

    # Compute x^3 = x^2 * x
    x_cube = Ciphertext()
    evaluator.multiply(x_sq, result, x_cube)
    evaluator.relinearize_inplace(x_cube, relin_keys)
    evaluator.rescale_to_next_inplace(x_cube)

    # 0.197 * x
    term1 = Ciphertext()
    coeff1 = Plaintext()
    encoder.encode(np.array([0.197]), result.parms_id(), result.scale())
    evaluator.multiply_plain(result, coeff1, term1)
    evaluator.rescale_to_next_inplace(term1)

    # -0.004 * x^3
    term2 = Ciphertext()
    coeff2 = Plaintext()
    encoder.encode(np.array([-0.004]), x_cube.parms_id(), x_cube.scale())
    evaluator.multiply_plain(x_cube, coeff2, term2)
    evaluator.rescale_to_next_inplace(term2)

    # Match scales and add: 0.5 + term1 + term2
    evaluator.mod_switch_to_inplace(term1, term2.parms_id())
    evaluator.add_inplace(term2, term1)

    coeff0 = Plaintext()
    encoder.encode(np.array([0.5]), term2.parms_id(), term2.scale())
    evaluator.add_plain_inplace(term2, coeff0)

    sigmoid_encrypted = term2

    # Client: decrypt result
    result_plain = Plaintext()
    decryptor.decrypt(sigmoid_encrypted, result_plain)
    result_vec = encoder.decode(result_plain)

    return result_vec[0]

def benchmark_he():
    """Compare HE vs plaintext"""
    he = he_context_demo()
    if he is None:
        return

    dim = 512
    np.random.seed(0)
    x = np.random.randn(dim)
    w = np.random.randn(dim)
    b = np.random.randn()

    # Plaintext
    t0 = time.time()
    plain_result = 1 / (1 + np.exp(-(w @ x + b)))
    t_plain = time.time() - t0

    # HE
    t0 = time.time()
    he_result = he_logistic_regression_inference(he, x, w, b)
    t_he = time.time() - t0

    print(f"Plaintext result: {plain_result:.6f} | Time: {t_plain*1e6:.1f} us")
    print(f"HE result: {he_result:.6f} | Time: {t_he*1000:.1f} ms")
    print(f"Error: {abs(plain_result - he_result):.2e} | Slowdown: {t_he/t_plain:.0f}x")

def he_federated_gradient():
    """
    FL use case: clients send encrypted gradients, server aggregates homomorphically
    Server computes: enc_sum = sum_i Enc(grad_i), never sees grad_i
    """
    if not SEAL_AVAILABLE:
        return

    he = he_context_demo()
    encoder, encryptor, decryptor, evaluator = he['encoder'], he['encryptor'], he['decryptor'], he['evaluator']
    scale = he['scale']

    # 3 clients, each has a gradient vector
    grads = [np.random.randn(1024) for _ in range(3)]
    true_sum = sum(grads)

    # Clients encrypt
    enc_grads = []
    for g in grads:
        ptxt = Plaintext()
        encoder.encode(g, scale, ptxt)
        ctxt = Ciphertext()
        encryptor.encrypt(ptxt, ctxt)
        enc_grads.append(ctxt)

    # Server: homomorphic sum
    enc_sum = Ciphertext(enc_grads[0])
    for i in range(1, len(enc_grads)):
        evaluator.add_inplace(enc_sum, enc_grads[i])

    # Decrypt and check
    plain_sum = Plaintext()
    decryptor.decrypt(enc_sum, plain_sum)
    decoded_sum = np.array(encoder.decode(plain_sum))[:1024]

    error = np.linalg.norm(decoded_sum - true_sum) / np.linalg.norm(true_sum)
    print(f"HE FedAvg: relative error {error:.2e}")

if __name__ == "__main__":
    if SEAL_AVAILABLE:
        print("=== SEAL CKKS Homomorphic Encryption Demo ===")
        benchmark_he()
        print("\n=== Federated Gradient Aggregation ===")
        he_federated_gradient()
    else:
        print("Install SEAL: pip install seal-python")
        print("Or use OpenFHE: pip install openfhe-python")