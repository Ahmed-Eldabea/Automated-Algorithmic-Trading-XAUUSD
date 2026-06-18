import os
import sys
import time
import random
import hashlib
import ecdsa
import base58

# =========================================================================
# ⚙️ BITCOIN PUZZLE 71 CONFIGURATIONS
# =========================================================================
# Official hexadecimal and decimal search space boundaries for Puzzle 71
START_HEX = 0x400000000000000000
END_HEX   = 0x7fffffffffffffffff
TARGET_ADDRESS = "1PWo3JeB9jrGwfHDNpdGK54CRas7fsVzXU"

def private_key_to_address(private_key_int):
    """
    Derives a standard Bitcoin Mainnet Legacy Address (1...) from a raw private key integer.
    Performs Elliptic Curve Cryptography (secp256k1), SHA-256, and RIPEMD-160 hashing.
    """
    # Convert integer key to 32-byte big-endian format
    private_key_bytes = private_key_int.to_bytes(32, byteorder='big')
    
    # Generate uncompressed public key using secp256k1 curve
    sk = ecdsa.SigningKey.from_string(private_key_bytes, curve=ecdsa.SECP256k1)
    vk = sk.verifying_key
    public_key_bytes = b'\x04' + vk.to_string()
    
    # Perform double hashing: SHA-256 followed by RIPEMD-160
    sha256_hash = hashlib.sha256(public_key_bytes).digest()
    ripemd160 = hashlib.new('ripemd160')
    ripemd160.update(sha256_hash)
    public_key_hash = ripemd160.digest()
    
    # Append Network Byte (Mainnet = 0x00)
    network_byte = b'\x00' + public_key_hash
    
    # Calculate SHA-256 double checksum (first 4 bytes)
    checksum = hashlib.sha256(hashlib.sha256(network_byte).digest()).digest()[:4]
    
    # Encode complete byte array to Base58 String
    address = base58.b58encode(network_byte + checksum).decode('utf-8')
    return address

def start_hunting():
    print("=" * 70)
    print("🚀 BITCOIN PUZZLE 71 RESOLUTION ENGINE ONLINE")
    print(f"🎯 Target Address : {TARGET_ADDRESS}")
    print(f"📦 Search Space   : {hex(START_HEX)} -> {hex(END_HEX)}")
    print("=" * 70)
    
    keys_checked = 0
    start_time = time.time()
    
    # Select a pseudo-random entry point within the official puzzle boundaries
    current_key = random.randint(START_HEX, END_HEX)
    
    try:
        while True:
            # Derive address from current operational key
            generated_address = private_key_to_address(current_key)
            keys_checked += 1
            
            # Optimized logging polling rate to maximize CPU throughput
            if keys_checked % 5000 == 0:
                elapsed_time = time.time() - start_time
                speed = keys_checked / elapsed_time if elapsed_time > 0 else 0
                print(f"🔮 Keys Checked: {keys_checked} | Throughput: {speed:.2f} keys/sec | Current HEX: {hex(current_key)}")
            
            # Deterministic Verification Check (Jackpot Hit Condition)
            if generated_address == TARGET_ADDRESS:
                print("\n" + "🎉" * 25)
                print("💥 CRITICAL HIT: CRYPTOGRAPHIC MATCH FOUND!")
                print(f"🔑 Private Key (HEX): {hex(current_key)}")
                print(f"🔑 Private Key (DEC): {current_key}")
                print("🎉" * 25)
                
                # Immediate immutable local disk logging to prevent data loss
                output_filename = "JACKPOT_PRIVATE_KEY.txt"
                with open(output_filename, "w") as f:
                    f.write(f"FOUND KEY FOR PUZZLE 71:\nHEX: {hex(current_key)}\nDEC: {current_key}\n")
                print(f"💾 Secure record successfully exported to: {output_filename}")
                break
                
            # Linear increment loop progression
            current_key += 1
            if current_key > END_HEX:
                # Wrap-around with new pseudo-random vector generation
                current_key = random.randint(START_HEX, END_HEX)
                
    except KeyboardInterrupt:
        print("\n🛑 Execution safely suspended by user. Resource handles released.")
    except Exception as e:
        print(f"\n⚠️ Unexpected Engine Runtime Error: {e}")

if __name__ == "__main__":
    start_hunting()