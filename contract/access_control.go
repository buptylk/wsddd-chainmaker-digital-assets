package main

import (
	"errors"
	"fmt"

	"chainmaker.org/chainmaker/contract-sdk-go/v2/sdk"
	"chainmaker.org/chainmaker/contract-utils/standard"
)

// nfaAdminStore adapts NFA admin state to the shared AccessControl interface.
type nfaAdminStore struct {
}

// getAccessControl returns the NFA access control adapter.
func (c *CMNFAContract) getAccessControl() standard.AccessControl {
	if c.accessControl == nil {
		c.accessControl = standard.NewDefaultAccessControl(nfaAdminStore{})
	}
	return c.accessControl
}

// GetAdmins loads the single NFA admin from contract state.
func (nfaAdminStore) GetAdmins() ([]string, error) {
	admin, _, err := sdk.Instance.GetStateFromKeyWithExists(adminStoreKey)
	if err != nil {
		return nil, fmt.Errorf("get admin failed, err:%s", err)
	}
	if len(admin) == 0 {
		return nil, errors.New("admin is empty")
	}
	return []string{admin}, nil
}

// SetAdmins stores the single NFA admin in contract state.
func (nfaAdminStore) SetAdmins(admins []string) error {
	if len(admins) != 1 {
		return errors.New("nfa only supports one admin")
	}
	return sdk.Instance.PutStateFromKey(adminStoreKey, admins[0])
}
