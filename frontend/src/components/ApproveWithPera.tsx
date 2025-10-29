/**
 * ApproveWithPera Component
 * Allows approval of redistribution requests via Pera Wallet.
 * 
 * Note: Production wallet integration requires thorough testing and may need
 * adjustments based on wallet behavior and network conditions.
 */
import { useState, useEffect } from 'react';
import { PeraWalletConnect } from '@perawallet/connect';
import axios from 'axios';
import { toast } from 'sonner';
import algosdk from 'algosdk';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const ALGOD_ADDRESS = import.meta.env.VITE_ALGOD_ADDRESS || 'https://testnet-api.algonode.cloud';
const APP_ID = import.meta.env.VITE_APP_ID || '';

// Initialize Pera Wallet
const peraWallet = new PeraWalletConnect({
  chainId: 416002, // TestNet
  bridge: 'https://bridge.perawallet.app',
});

export default function ApproveWithPera() {
  const [connected, setConnected] = useState(false);
  const [address, setAddress] = useState<string | null>(null);
  const [approving, setApproving] = useState<number | null>(null);

  useEffect(() => {
    // Check if already connected
    peraWallet.reconnectSession().then((accounts) => {
      if (accounts.length > 0) {
        setConnected(true);
        setAddress(accounts[0]);
      }
    });

    // Listen for disconnect
    peraWallet.connector?.on('disconnect', () => {
      setConnected(false);
      setAddress(null);
    });
  }, []);

  const handleConnect = async () => {
    try {
      const accounts = await peraWallet.connect();
      if (accounts.length > 0) {
        setConnected(true);
        setAddress(accounts[0]);
        toast.success('Connected to Pera Wallet');
      }
    } catch (error: any) {
      console.error('Failed to connect:', error);
      if (error?.data?.type !== 'CONNECT_MODAL_CLOSED') {
        toast.error(`Failed to connect: ${error.message}`);
      }
    }
  };

  const handleDisconnect = () => {
    peraWallet.disconnect();
    setConnected(false);
    setAddress(null);
    toast.info('Disconnected from Pera Wallet');
  };

  const handleApproveWithWallet = async (reqId: number) => {
    if (!address || !APP_ID) {
      toast.error('Not connected or APP_ID not set');
      return;
    }

    try {
      setApproving(reqId);

      // Initialize Algorand client
      const algodClient = new algosdk.Algodv2('', ALGOD_ADDRESS);

      // Get suggested parameters
      const params = await algodClient.getTransactionParams().do();

      // Create ApplicationCall transaction for approve_request method
      // Method: approve_request(uint64)
      const txn = algosdk.makeApplicationNoOpTxnFromObject({
        from: address,
        suggestedParams: params,
        appIndex: parseInt(APP_ID),
        appArgs: [
          algosdk.encodeUint64(reqId), // req_id as uint64
        ],
      });

      // Sign and send transaction via Pera Wallet
      const signedTxn = await peraWallet.signTransaction([[{ txn, signers: [] }]]);
      
      // Note: Pera Wallet may return signed transaction or send it directly
      // This is a simplified version - production code should handle both cases
      if (Array.isArray(signedTxn) && signedTxn.length > 0) {
        const stxn = signedTxn[0];
        if ('txID' in stxn) {
          // Transaction was already sent
          toast.success(`Request ${reqId} approved! TX: ${stxn.txID}`);
        } else {
          // Send manually
          const txid = await algodClient.sendRawTransaction(stxn).do();
          await algosdk.waitForConfirmation(algodClient, txid, 10);
          toast.success(`Request ${reqId} approved! TX: ${txid}`);
        }
      }
    } catch (error: any) {
      console.error('Failed to approve with wallet:', error);
      toast.error(`Failed to approve: ${error.message}`);
    } finally {
      setApproving(null);
    }
  };

  return (
    <div className="container mx-auto p-6">
      <div className="max-w-md mx-auto bg-white rounded-lg shadow-md p-6">
        <h2 className="text-2xl font-bold mb-4">Pera Wallet Approval</h2>
        
        {!connected ? (
          <div>
            <p className="text-gray-600 mb-4">
              Connect your Pera Wallet to approve requests on-chain.
            </p>
            <button
              onClick={handleConnect}
              className="w-full px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600"
            >
              Connect Pera Wallet
            </button>
          </div>
        ) : (
          <div>
            <div className="mb-4 p-3 bg-green-50 rounded">
              <p className="text-sm text-gray-600">Connected</p>
              <p className="text-xs font-mono text-gray-800 truncate">{address}</p>
            </div>
            <button
              onClick={handleDisconnect}
              className="w-full px-4 py-2 bg-red-500 text-white rounded hover:bg-red-600 mb-4"
            >
              Disconnect
            </button>
            <p className="text-sm text-gray-600">
              To approve a request, use the Approve button in the RequestsList component.
              This will use your connected Pera Wallet to sign the transaction.
            </p>
          </div>
        )}

      </div>
      
      {connected && (
        <div className="mt-6 p-4 bg-yellow-50 border border-yellow-200 rounded">
          <p className="text-sm text-yellow-800">
            <strong>Note:</strong> Wallet integration requires testing. Ensure Pera Wallet
            is configured for TestNet and you have sufficient ALGO for transaction fees.
          </p>
        </div>
      )}
    </div>
  );
}
